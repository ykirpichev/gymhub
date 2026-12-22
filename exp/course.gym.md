---
id: rattle
title: Rattle
publish: upload
langs: rattle
gpu: false
---

Trial.

# 1 · Trial

## A bug that passes its tests
id: why_proofs
minutes: 12
summary: See an overflow that tests miss and a proof finds before the program runs.
concepts: why Rattle, overflow, tests and proofs, counterexample

A program splits a range in half thousands of times a day. It adds both ends and divides by two:

```rust
fn midpoint(low: u8, high: u8) -> u8 {
    (low + high) / 2
}
```

Its tests pass: `midpoint(10, 20)` is 15 and `midpoint(0, 100)` is 50. Then somebody calls `midpoint(200, 250)`. The sum is 450 and a `u8` stops at 255, so the addition overflows. Optimized Rust wraps around by default and returns 97, which is outside the range.

This mistake is famous. Java’s library had it in its binary search for about nine years, until arrays grew long enough for the sum of two positions to overflow an `int`. The code had been tested, reviewed and copied from a textbook.

Here is the same function in Rattle, with a repaired body.

```rattle
#[total]
fn midpoint(low: u8, high: u8) -> u8
    requires { low ≤ high }
    ensures { result ≡ (low + high) / 2 }
{
    low + (high - low) / 2
}

#[unconfined]
fn main() {
    println!("{} {}", midpoint(10, 20), midpoint(200, 250));
}
```

**Expected output**

```text
15 225
```

**Step by step**

1. `requires` says what every caller must provide: the ends are in order. That makes `high - low` safe.
2. `ensures` says what the function promises: the exact midpoint, rounded down. The sign `≡` means “equals”. Inside the braces numbers have no upper limit, so `low + high` means the real sum there.
3. The body never computes the large sum. It moves half the distance up from `low`.
4. Before anything runs, the compiler proves the promise for every pair of bytes in order. There are 32,896 such pairs, and the proof doesn’t try them one at a time. `#[total]` adds that the function always ends and never panics. `main` prints, so it carries `#[unconfined]` instead.

**See the bug get caught.** Replace the body with `(low + high) / 2` and run it. You get no wrong answer, because there is no program to run. The checker reports a **goal**, a single fact that it has to establish, and an input for which it is false:

```
goal overflow_add-result, line 6 : (args.low + args.high) < (2 ^ 8)
  -- the goal fails, at known.args.low = 128, known.args.high = 128
```

That is the exchange in one picture. A test asks “is the answer right for this input?” A proof asks “is there any input for which it’s wrong?”

| Approach | What it checks | What gets past it |
|---|---|---|
| Tests | The inputs you thought of | Every other input |
| Rust’s compiler | Memory safety and data races in safe code | Wrong answers, overflow, a bad index at run time |
| Rattle | Those too, no overflow in `+`, and any promise you write down | A promise that says the wrong thing, or a program that runs out of stack or memory |

**Why now?** Proofs used to cost more than most programs were worth. Two things have changed that. Many small goals are now proved by **tactics**, programs that search for a proof, as happened here. And a growing share of code is written by AI models, faster than people can review it. With a checked contract you review the promise, which is short, and leave the body to the checker.

**Where Rattle fits.** Several tools prove programs correct:

| Tool | How you work |
|---|---|
| Dafny | Write in Dafny’s own language. A solver answers most goals, and the program is translated to C#, Go and others |
| Verus | Annotate a subset of Rust. A solver answers the goals, and the Rust compiler makes the executable |
| Lean | A general proof assistant and functional language, used for mathematics as well as programs |
| Rattle | Write in a language much like Rust, with proofs in AnTT. A small proof checker accepts or rejects them. The step from the compiler’s intermediate code to the machine code is proved too |

**What it costs.** You write contracts, and sometimes a proof takes longer than the code. Rattle is also a research preview: it runs on x86-64 Linux only, isn’t maintained, and hasn’t had a security audit. Its proofs assume that its front end, its proof checker and its model of the processor are right. Learn it for the way of thinking, which carries over to the other tools, and don’t ship it to production.

**Predict** · Would testing `midpoint` with 1,000 random pairs of bytes find the overflow?

<details><summary>Show the reasoning</summary>

Almost certainly. About half of all pairs add up to more than 255. For 64-bit positions the same bug needs a sum above 18 quintillion, so tests on real arrays never get there. How likely a test is to find a bug depends on how rare the bad inputs are. A proof doesn’t depend on that.

</details>

## Repair a battery gauge
id: battery_gauge
difficulty: easy
minutes: 8
summary: Fix an overflow that only the first few readings avoid.
concepts: overflow, widening, contracts

A battery reports its charge as a byte, from 0 for empty to 255 for full. The gauge on the screen shows a percentage: `level * 100 / 255`, rounded down. A reading of 128 should show 50, and 255 should show 100.

The starter came with three passing tests, for the readings 0, 1 and 2. Run it and read the goal that fails. Then change the body so that the checker accepts it. The contract is already right, so leave it alone.

You need one tool that the lesson didn’t use. `level as u16` turns the byte into a 16-bit number, which can hold values up to 65,535. `n as u8` turns a number back into a byte, and the checker must be able to see that it fits.

### Hints
- For which reading does `level * 100` first exceed 255?
- Do the multiplication on 16-bit numbers. What is the largest product, and does it fit?
- Convert before you multiply, then convert the final quotient back: `(... / 255) as u8`.

### Starter
```rattle
#[total]
pub fn solve(level: u8) -> u8
    ensures { result ≡ level * 100 / 255 }
{
    level * 100 / 255
}
```

### Solution
```rattle
#[total]
pub fn solve(level: u8) -> u8
    ensures { result ≡ level * 100 / 255 }
{
    (level as u16 * 100 / 255) as u8
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(level):
    return level * 100 // 255

def cases():
    return [dict(zip(['level'], values)) for values in [
        (0,),
        (1,),
        (2,),
        (3,),
        (128,),
        (254,),
        (255,),
    ]]

def build():
    return Problem(slug="battery_gauge", title='Repair a battery gauge', difficulty="easy",
                   summary='Fix an overflow that only the first few readings avoid.',
                   params=['level'], reference=reference, functional_cases=cases)
```

### Editorial
The starter fails from a reading of 3 on, where the product is 300. The three tests stop just before that.

After widening, the largest product is 25,500, which fits in a `u16`. The quotient is at most 100, so the cast back to `u8` is safe too. The checker proves both facts from the range of `level`.

Dividing first, as in `level / 255 * 100`, never overflows, but it shows 0 for every reading below 255. The checker rejects that body as well, because it breaks the promise. In Rust, only a test on the right reading would tell you.

```rattle
#[total]
pub fn solve(level: u8) -> u8
    ensures { result ≡ level * 100 / 255 }
{
    (level as u16 * 100 / 255) as u8
}
```

## Who owns the value now?
id: rust_quick_ownership
minutes: 10
summary: Refresh moves, shared borrows and exclusive borrows with one list of crates.
concepts: Rust refresher, moves, borrowing, references

Rattle takes its ownership rules from Rust. If you know them, skim the table and go on to the exercise. If they’re new, this page is enough for the next chapters, and [Ownership and moves](https://gymhub.dev/gyms/rust/ownership) in the Rust course has many more exercises.

Every value has one owner. When you pass a value to a function, you choose between three deals.

```rattle
fn total(items: &[u8]) -> u8 {
    let mut sum: u8 = 0;
    for &n in items {
        sum = sum.saturating_add(n);
    }
    sum
}

fn add_label(items: &mut Vec<u8>, label: u8) {
    items.push(label);
}

fn close(items: Vec<u8>) -> usize {
    items.len()
}

#[unconfined]
fn main() {
    let mut crates = vec![3, 4];
    println!("{}", total(&crates));
    add_label(&mut crates, 9);
    println!("{:?}", crates);
    println!("{}", close(crates));
}
```

**Expected output**

```text
7
[3, 4, 9]
3
```

**Step by step**

1. `total(&crates)` lends the list for reading. `main` still owns it afterward.
2. `add_label(&mut crates, 9)` lends it for writing. Nobody else can look at the list during the call, and `main` sees the change.
3. `close(crates)` gives the list away. The memory is freed at the end of `close`, and `main` can’t use `crates` again.

| The parameter’s type | The caller writes | The function may | Afterward the caller |
|---|---|---|---|
| `&T` | `&x` | Read | Still has `x`, unchanged |
| `&mut T` | `&mut x` | Read and change | Still has `x`, perhaps changed |
| `T` | `x` | Do anything, including destroy it | No longer has `x` |
| `T`, for a small type such as `u8` or `bool` | `x` | Do anything with its copy | Still has `x`, unchanged |

The last row needs a type that is `Copy`. Numbers, `bool`, `char` and shared references are. `Vec`, `String` and `Box` aren’t.

**Two rules for borrows.** At any time a value has either any number of `&` borrows or a single `&mut` borrow. And no borrow may outlive the value. The compiler checks both, so a proof about a function never has to worry that somebody else changes a list while it works.

**Lifetimes.** A name such as `'a` stands for how long a borrow lasts. You mostly leave it out. You write it when a function returns a borrow and has more than one candidate for where it came from: `fn pick<'a>(x: &'a [u8], y: &'a [u8]) -> &'a [u8]`. See [Lifetimes](https://gymhub.dev/gyms/rust/rust_lifetimes).

**Predict** · What happens if `main` calls `total(&crates)` once more after `close(crates)`?

<details><summary>Show the reasoning</summary>

It doesn’t compile. `close` took ownership, so there is no list left to lend. Call `total` before `close`, or let `close` borrow the list instead.

</details>

## Repair an undo log
id: undo_log
difficulty: easy
minutes: 8
summary: Choose the right kind of parameter for a helper that changes a list.
concepts: borrowing, mutable references, Vec

An editor keeps a log of the keys you pressed. A nonzero event adds that key to the log. A zero means “undo” and removes the latest key. An undo on an empty log does nothing. Return the log after all events.

For `[5, 6, 0, 7]` return `[5, 7]`.

The starter doesn’t compile. Its helper takes the log away from the loop. Read the error, then change what `apply` receives and what the loop passes. Keep the helper.

### Hints
- Who owns `log` after the first call to `apply`?
- The helper has to change a list that the loop keeps using. Which row of the table fits?
- Write `log: &mut Vec<u8>` in the helper and `&mut log` at the call.

### Starter
```rattle
pub fn solve(events: &[u8]) -> Vec<u8> {
    fn apply(mut log: Vec<u8>, event: u8) {
        if event == 0 {
            log.pop();
        } else {
            log.push(event);
        }
    }

    let mut log = Vec::new();
    for &event in events {
        apply(log, event);
    }
    log
}
```

### Solution
```rattle
pub fn solve(events: &[u8]) -> Vec<u8> {
    fn apply(log: &mut Vec<u8>, event: u8) {
        if event == 0 {
            log.pop();
        } else {
            log.push(event);
        }
    }

    let mut log = Vec::new();
    for &event in events {
        apply(&mut log, event);
    }
    log
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(events):
    log = []
    for event in events:
        if event:
            log.append(event)
        elif log:
            log.pop()
    return log

def cases():
    return [dict(zip(['events'], values)) for values in [
        ([5, 6, 0, 7],),
        ([],),
        ([0, 0, 4],),
        ([1, 2, 0, 0, 0, 3],),
        ([9, 9, 9],),
        ([255, 0],),
    ]]

def build():
    return Problem(slug="undo_log", title='Repair an undo log', difficulty="easy",
                   summary='Choose the right kind of parameter for a helper that changes a list.',
                   params=['events'], reference=reference, functional_cases=cases)
```

### Editorial
The helper changes a list that outlives the call, so it borrows the list exclusively. Each iteration lends the log again, and the borrow ends when `apply` returns.

Taking the `Vec` and returning it would also work: `log = apply(log, event)`. That style says that the helper may replace the whole list. The `&mut` says that it only edits it.

`pop` on an empty list returns `None`, so an undo with nothing to undo needs no test.

```rattle
pub fn solve(events: &[u8]) -> Vec<u8> {
    fn apply(log: &mut Vec<u8>, event: u8) {
        if event == 0 {
            log.pop();
        } else {
            log.push(event);
        }
    }

    let mut log = Vec::new();
    for &event in events {
        apply(&mut log, event);
    }
    log
}
```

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
2. `match` takes the value apart. `self` is a reference, so `*self` is the vehicle behind it. Each arm names what it needs, such as `hours`.
3. `Season` is a different type with the same ability. `dearer` accepts any two types that have `Priced`.

| To say | Write | Watch out for |
|---|---|---|
| “All of these” | `struct S { a: u8, b: u8 }` | In Rattle a struct also needs `#[derive(Drop)]` if you let it go out of scope |
| “One of these” | `enum E { A, B(u8), C { n: u8 } }` | A `match` must cover every variant |
| “Belongs to this type” | `impl S { fn f(&self) { .. } }` | `&self` reads, `&mut self` changes, `self` uses up |
| “Can do this” | `trait T { fn f(&self); }` | Each type needs its own `impl T for S` |
| “Any type that can” | `fn g<A: T>(a: &A)` | The body may use only what `T` offers |

**What does derive do?** `#[derive(Clone, Copy)]` asks the compiler to write the code that copies a value, field by field.

**One difference from Rust.** These types derive `Copy`, so nothing has to be cleaned up. In Rust you could leave every derive out. Rattle refuses to lose a value silently unless its type says that this is fine. Chapter 16 turns that rule into a tool.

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

## Pack eight switches into a byte
id: bit_flags
minutes: 10
summary: Set, test and clear one bit, and say in a contract which bits changed.
concepts: bitwise operators, shifts, masks, flags

A device reports eight switches in one byte. The lowest bit is switch 0, and the highest is switch 7. To touch one switch and leave the others alone, build a **mask**: a byte with only that bit set.

```rattle
#[total]
fn turn_on(flags: u8, place: u8) -> u8
    requires { place < 8 }
    ensures { result ≡ bit_or flags (2 ^ place) }
{
    flags | (1 << place)
}

#[total]
fn is_on(flags: u8, place: u8) -> bool
    requires { place < 8 }
    ensures { result ≡ ltb 0 (bit_and flags (2 ^ place)) }
{
    flags & (1 << place) > 0
}

#[unconfined]
fn main() {
    let flags = turn_on(0b0000_0101, 1);
    println!("{:08b} {} {}", flags, is_on(flags, 1), is_on(flags, 3));
    println!("{:08b} {}", !flags, flags.count_ones());
}
```

**Expected output**

```text
00000111 true false
11111000 3
```

**Step by step**

1. `1 << 1` is `0000_0010`. `|` keeps every bit that is set on either side, so switch 1 goes on and switches 0 and 2 stay on.
2. `&` keeps only bits that are set on both sides. With the mask, the answer is 0 or the mask itself.
3. In a contract, `ltb a b` is the test `a < b` as a `bool`, so `is_on` promises `true` exactly when the masked number is above 0.
4. `!` flips all eight bits, and `count_ones` counts the switches that are on.

| To do this to bit `k` | Write | In a contract |
|---|---|---|
| Turn it on | `x \| (1 << k)` | `bit_or x (2 ^ k)` |
| Flip it | `x ^ (1 << k)` | `bit_xor x (2 ^ k)` |
| Test it | `x & (1 << k) != 0` | `0 < bit_and x (2 ^ k)` |

Turning a bit off is your exercise.

**Three signs change their meaning in a contract.** There `^` is a power, as in `2 ^ place`, and there is no `<<`. A shift left multiplies by a power of two and drops the bits that don’t fit: `x * 2 ^ k % 256` for a byte. A shift right divides by a power of two. The bitwise operators are the functions `bit_and`, `bit_or` and `bit_xor`.

**What must you prove?** Only that the shift is less than 8 for a byte. That is why both functions ask for `place < 8`. The operators `&`, `|`, `^` and `!` never overflow, so they need nothing.

**Predict** · Why can’t `turn_on` use `flags + (1 << place)`?

<details><summary>Show the reasoning</summary>

If the switch is already on, the addition carries into the next bit: `0b0101 + 0b0001` is `0b0110`. Switch 0 goes off and switch 1 goes on. If the carry runs past switch 7, the sum doesn’t fit, and there the checker stops you.

</details>

## Turn a switch off
id: clear_flag
difficulty: easy
minutes: 8
summary: Clear one bit of a byte and leave the other seven alone.
concepts: masks, complement, shifts

Turn switch `place` off and leave the other switches as they are. A switch that is already off stays off. For flags `0b0111` and place 1, return `0b0101`, which is 5.

The starter subtracts the mask. Find out when that is wrong, then write the body with bitwise operators only.

### Hints
- What does the starter do if the switch is already off?
- You want a byte with every bit set except one. How do you get it from the mask?
- Combine that byte with `flags` so that a bit survives only if both have it.

### Starter
```rattle
#[total]
pub fn solve(flags: u8, place: u8) -> u8
    requires { place < 8 }
    ensures { result ≡ bit_and flags (255 - 2 ^ place) }
{
    flags - (1 << place)
}
```

### Solution
```rattle
#[total]
pub fn solve(flags: u8, place: u8) -> u8
    requires { place < 8 }
    ensures { result ≡ bit_and flags (255 - 2 ^ place) }
{
    flags & !(1 << place)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(flags, place):
    if not place < 8:
        raise ValueError("requires place < 8")
    return flags & ~(1 << place)

def cases():
    return [dict(zip(['flags', 'place'], values)) for values in [
        (7, 1),
        (5, 1),
        (0, 0),
        (255, 7),
        (255, 0),
        (128, 7),
        (127, 7),
    ]]

def build():
    return Problem(slug="clear_flag", title='Turn a switch off', difficulty="easy",
                   summary='Clear one bit of a byte and leave the other seven alone.',
                   params=['flags', 'place'], reference=reference, functional_cases=cases)
```

### Editorial
`!(1 << place)` has every bit set except the one to clear. The `&` lets the other seven through and forces that one to 0.

The subtraction is right only if the switch is on. With flags 5 and place 1 it borrows from a higher bit and gives 3, and with flags 0 it goes below zero. Clearing with a mask gives the same answer when you do it twice, so you never have to know the old state.

```rattle
#[total]
pub fn solve(flags: u8, place: u8) -> u8
    requires { place < 8 }
    ensures { result ≡ bit_and flags (255 - 2 ^ place) }
{
    flags & !(1 << place)
}
```

## Put a promise into a trait
id: trait_contract
minutes: 14
summary: Let generic code rely on what a method returns, for every type that implements it.
concepts: traits, ghost members, generic contracts

Generic code knows nothing about a type except its bounds. In Rust a bound promises that a method exists. It says nothing about what the method returns. In Rattle the trait can promise that as well.

The problem is how to say it. Each type computes its weight in its own way. So the trait declares a **ghost member**, a function that exists only in contracts, and each `impl` fills it in.

```rattle
#[derive(Clone, Copy)]
enum Slot {
    Empty,
    Holding(u8),
}

trait Weigh {
    ghost grams: { Self → ℕ };

    fn weight(&self) -> u8
        ensures { result ≡ grams self.now };
}

impl Weigh for Slot {
    ghost grams = { λ slot. elim slot [ types.Empty ↦ 0 | types.Holding g ↦ g ] };

    fn weight(&self) -> u8 {
        match *self {
            Slot::Empty => 0,
            Slot::Holding(grams) => grams,
        }
    }
}

fn is_heavier<T: Weigh>(left: &T, right: &T) -> bool
    ensures { result ≡ ltb (T-Weigh.grams right.now) (T-Weigh.grams left.now) }
{
    left.weight() > right.weight()
}

#[unconfined]
fn main() {
    println!("{}", is_heavier(&Slot::Holding(9), &Slot::Empty));
    println!("{}", is_heavier(&Slot::Empty, &Slot::Holding(9)));
}
```

**Expected output**

```text
true
false
```

**Step by step**

1. `ghost grams: { Self → ℕ };` declares a function from a value of the type to a number. It takes no space, and no code can call it.
2. `weight` promises to return that number. An `impl` can’t change the promise, only meet it.
3. For `Slot`, `λ slot. elim slot [ .. ]` is the function: 0 for `Empty`, and the stored number for `Holding`. The checker compares it with the body of `weight`.
4. `is_heavier` is proved once, for every type that implements `Weigh`. Its contract names the ghost member as `T-Weigh.grams`: the type parameter, a dash, the trait, and the member.

| Where | You write |
|---|---|
| In the trait | `ghost name: { TYPE };` and clauses that use `name` |
| In an `impl` | `ghost name = { DEFINITION };` and no clauses |
| In a generic function’s clause | `T-Trait.name` |

**What does `λ` mean?** `λ x. e` in a contract is like the closure `|x| e` in code. `elim` is like `match`, and `↦` stands where Rust has `=>`. `ltb a b` is the test `a < b` as a `bool`, while `a < b` alone is a claim.

**Reference card · Traits and generics**

| Question | Answer |
|---|---|
| What is it for? | One function that works for every type with a certain ability |
| How do you write it? | `trait T { fn f(&self) -> u8; }`, `impl T for S { .. }`, `fn g<A: T>(a: &A)`, or `a: &impl T` for short |
| What must you prove? | In each `impl`, the trait’s clauses. In the generic function, everything, for a type that you know nothing else about |
| What does a contract see? | The ghost members, as `A-T.name` |
| What differs from Rust? | A type parameter is linear. Write `A: T + Drop` if the function lets one go out of scope |

**What goes wrong first?** You write an `ensures` on a method in an `impl`. Rattle refuses it, because generic callers only ever see the trait. If one type has more to promise, add another method or ghost member to the trait.

**Predict** · Someone changes `Slot::Empty => 0` to `Slot::Empty => 1` in the body only. Which part fails to check, `weight` or `is_heavier`?

<details><summary>Show the reasoning</summary>

`weight` for `Slot`, because 1 isn’t `grams` of an empty slot. `is_heavier` isn’t affected. It was proved from the trait’s promise, without looking at any `impl`.

</details>

## Compare two tariffs
id: generic_tariff
difficulty: hard
minutes: 18
summary: Add a ghost member so that a generic function can prove its answer.
concepts: ghost members, trait bounds, generic contracts

A phone company has two tariffs. `Flat` charges a fixed fee, and `Metered` charges half of the minutes used, rounded down. Return the higher of the two charges.

The bodies are right. The trait promises nothing, though, so `higher` can’t prove anything about its result, and `solve` can’t either. Add what is missing:

1. A ghost member in `Tariff`, and a clause on `charge` that uses it.
2. A definition of that member in each `impl`.
3. A clause on `higher` that says which charge it returns.

### Hints
- Start with the trait: `ghost cents: { Self → ℕ };`. What should `charge` promise about `cents self.now`?
- The fields of a value are available in a definition: `λ it. it.fee`.
- `higher` has two type parameters, so its clause mentions both `A-Tariff.cents a.now` and `B-Tariff.cents b.now`. In the contract, `max x y` is the larger number.

### Starter
```rattle
#[total]
pub fn solve(fee: u8, minutes: u8) -> u8
    ensures { result ≡ max fee (minutes / 2) }
{
    trait Tariff {
        fn charge(&self) -> u8;
    }

    #[derive(Clone, Copy)]
    struct Flat { fee: u8 }

    #[derive(Clone, Copy)]
    struct Metered { minutes: u8 }

    impl Tariff for Flat {
        #[total]
        fn charge(&self) -> u8 { self.fee }
    }

    impl Tariff for Metered {
        #[total]
        fn charge(&self) -> u8 { self.minutes / 2 }
    }

    #[total]
    fn higher<A: Tariff, B: Tariff>(a: &A, b: &B) -> u8 {
        let x = a.charge();
        let y = b.charge();
        if x < y { y } else { x }
    }

    higher(&Flat { fee }, &Metered { minutes })
}
```

### Solution
```rattle
#[total]
pub fn solve(fee: u8, minutes: u8) -> u8
    ensures { result ≡ max fee (minutes / 2) }
{
    trait Tariff {
        ghost cents: { Self → ℕ };

        fn charge(&self) -> u8
            ensures { result ≡ cents self.now };
    }

    #[derive(Clone, Copy)]
    struct Flat { fee: u8 }

    #[derive(Clone, Copy)]
    struct Metered { minutes: u8 }

    impl Tariff for Flat {
        ghost cents = { λ it. it.fee };

        #[total]
        fn charge(&self) -> u8 { self.fee }
    }

    impl Tariff for Metered {
        ghost cents = { λ it. it.minutes / 2 };

        #[total]
        fn charge(&self) -> u8 { self.minutes / 2 }
    }

    #[total]
    fn higher<A: Tariff, B: Tariff>(a: &A, b: &B) -> u8
        ensures { result ≡ max (A-Tariff.cents a.now) (B-Tariff.cents b.now) }
    {
        let x = a.charge();
        let y = b.charge();
        if x < y { y } else { x }
    }

    higher(&Flat { fee }, &Metered { minutes })
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(fee, minutes):
    return max(fee, minutes // 2)

def cases():
    return [dict(zip(['fee', 'minutes'], values)) for values in [
        (20, 90),
        (50, 90),
        (0, 0),
        (0, 1),
        (127, 255),
        (255, 255),
        (45, 90),
    ]]

def build():
    return Problem(slug="generic_tariff", title='Compare two tariffs', difficulty="hard",
                   summary='Add a ghost member so that a generic function can prove its answer.',
                   params=['fee', 'minutes'], reference=reference, functional_cases=cases)
```

### Editorial
Facts pass through three layers here. Each `impl` proves that its `charge` equals its own formula. The trait turns that into one promise with a name, `cents`. `higher` uses only the promise, and its own clause repeats the name. At the call, `solve` knows the two types, so `cents` becomes `fee` and `minutes / 2`.

Leave out any layer and the chain breaks. That is the price of proving `higher` once instead of once per type.

You could also write `higher` without generics and compare two numbers. For two types that is simpler, and often the better design. The trait pays off when other code will add types that you don’t know yet.

```rattle
#[total]
pub fn solve(fee: u8, minutes: u8) -> u8
    ensures { result ≡ max fee (minutes / 2) }
{
    trait Tariff {
        ghost cents: { Self → ℕ };

        fn charge(&self) -> u8
            ensures { result ≡ cents self.now };
    }

    #[derive(Clone, Copy)]
    struct Flat { fee: u8 }

    #[derive(Clone, Copy)]
    struct Metered { minutes: u8 }

    impl Tariff for Flat {
        ghost cents = { λ it. it.fee };

        #[total]
        fn charge(&self) -> u8 { self.fee }
    }

    impl Tariff for Metered {
        ghost cents = { λ it. it.minutes / 2 };

        #[total]
        fn charge(&self) -> u8 { self.minutes / 2 }
    }

    #[total]
    fn higher<A: Tariff, B: Tariff>(a: &A, b: &B) -> u8
        ensures { result ≡ max (A-Tariff.cents a.now) (B-Tariff.cents b.now) }
    {
        let x = a.charge();
        let y = b.charge();
        if x < y { y } else { x }
    }

    higher(&Flat { fee }, &Metered { minutes })
}
```

## Pass a function and its contract
id: closure_contract
minutes: 12
summary: Accept a closure, keep its precondition and use its postcondition.
concepts: closures, Fn, requires, ensures, higher-order functions

A function that takes a closure can’t see its body. So how can it call one safely? It treats the closure like any other function: it has to meet the closure’s `requires`, and it may use its `ensures`.

```rattle
#[total]
fn on_both<F: Fn(u8) -> u8 + Drop>(left: u8, right: u8, change: F) -> (u8, u8)
    requires { (F-Fn.pre change left) × (F-Fn.pre change right) }
    ensures first { F-Fn.post change left result.0 }
    ensures second { F-Fn.post change right result.1 }
{
    (change(left), change(right))
}

#[unconfined]
fn main() {
    let next = |n: u8| -> u8
        requires { n < 9 }
        ensures { result ≡ n + 1 }
    { n + 1 };
    println!("{:?}", on_both(3, 8, next));
}
```

**Expected output**

```text
(4, 9)
```

**Step by step**

1. `next` is a closure with clauses. They come after its result type, and the body is then a block in braces.
2. `F-Fn.pre change left` means “the closure `change` accepts the argument `left`”. `on_both` doesn’t know what that takes, so it passes the question on to its caller.
3. `F-Fn.post change left result.0` means “`change` promises `result.0` for the argument `left`”.
4. In `main` the type of the closure is known. The checker replaces `pre` with `n < 9` and checks 3 and 8.

| Name | Read it as |
|---|---|
| `F-Fn.pre f x` | `f` may be called with `x` |
| `F-Fn.post f x y` | If `f x` returns `y`, this is what you know |
| `ensures first { .. }` | A clause with a name. Messages about it use that name |

**Three kinds of closures.** `Fn` can be called many times and only reads what it captured. `FnMut` may change what it captured. `FnOnce` can be called once, since it may use up what it captured. Ask for the weakest one that your body allows. The `+ Drop` is there because Rattle wants to know that the closure may be thrown away at the end.

**A shortcut.** If your function should only accept closures without a `requires` clause, write `F: Fn(u8) -> u8 + Drop + std::marker::Unconditional`. Then you don’t need the `pre` clause at all.

**Predict** · Change the call to `on_both(3, 9, next)`. Where does the error appear, in `on_both` or in `main`?

<details><summary>Show the reasoning</summary>

In `main`. `on_both` was proved for every closure and is still right. `main` has to show `9 < 9` and can’t.

</details>

## Apply a price rule twice
id: apply_twice
difficulty: hard
minutes: 20
summary: State what it takes to call a closure on its own result.
concepts: Fn, pre, post, quantifiers, closures

A shop raises a price by one, twice in a row. The helper `twice` applies any rule to a number and then to the result. Complete its contract, so that `solve` can use it. Keep both bodies.

This is harder than calling the closure on two numbers that the caller knows. The second call gets a number that only the closure can produce. So `twice` needs a promise about every number that the first call may return.

You need two sentences about a number in the middle. Here are their shapes:

| To say | Write |
|---|---|
| For every number `mid`: if `P mid`, then `Q mid` | `(mid : ℕ) → P mid → Q mid` |
| There is a number `mid` with `P mid` and `Q mid` | `(mid : ℕ) × P mid × Q mid` |

### Hints
- What does the first call `rule(x)` need? That is the first half of the `requires` clause.
- For the second call: whatever `mid` the first call may return, the rule has to accept it. “May return” is `F-Fn.post rule x mid`.
- For the `ensures` clause: there was a `mid` that the first call returned, and `result` is what the second call returned for it.

### Starter
```rattle
#[total]
pub fn solve(price: u8) -> u8
    requires { price < 100 }
    ensures { result ≡ price + 2 }
{
    #[total]
    fn twice<F: Fn(u8) -> u8 + Drop>(rule: F, x: u8) -> u8
        requires { F-Fn.pre rule x }
    {
        let mid = rule(x);
        rule(mid)
    }

    let raise = |n: u8| -> u8
        requires { n < 200 }
        ensures { result ≡ n + 1 }
    { n + 1 };

    twice(raise, price)
}
```

### Solution
```rattle
#[total]
pub fn solve(price: u8) -> u8
    requires { price < 100 }
    ensures { result ≡ price + 2 }
{
    #[total]
    fn twice<F: Fn(u8) -> u8 + Drop>(rule: F, x: u8) -> u8
        requires first { F-Fn.pre rule x }
        requires second { (mid : ℕ) → F-Fn.post rule x mid → F-Fn.pre rule mid }
        ensures { (mid : ℕ) × F-Fn.post rule x mid × F-Fn.post rule mid result }
    {
        let mid = rule(x);
        rule(mid)
    }

    let raise = |n: u8| -> u8
        requires { n < 200 }
        ensures { result ≡ n + 1 }
    { n + 1 };

    twice(raise, price)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(price):
    if price >= 100:
        raise ValueError("requires price < 100")
    return price + 2

def cases():
    return [dict(zip(['price'], values)) for values in [
        (3,),
        (0,),
        (98,),
        (99,),
        (50,),
    ]]

def build():
    return Problem(slug="apply_twice", title='Apply a price rule twice', difficulty="hard",
                   summary='State what it takes to call a closure on its own result.',
                   params=['price'], reference=reference, functional_cases=cases)
```

### Editorial
Writing `x < 199` into `twice` wouldn’t help. The helper is proved for every closure `F`, and another closure might refuse 50. Only `F-Fn.pre` speaks about the closure that was passed.

The second precondition covers every number that the first call may return, because a contract can allow several results. `solve` then has to show: if `mid ≡ price + 1`, then `mid < 200`.

The `ensures` clause names the number in the middle without saying which one it is. `solve` takes it apart: some `mid` equals `price + 1`, and `result` equals `mid + 1`. You will see the same two shapes for any function that runs other functions in a row.

```rattle
#[total]
pub fn solve(price: u8) -> u8
    requires { price < 100 }
    ensures { result ≡ price + 2 }
{
    #[total]
    fn twice<F: Fn(u8) -> u8 + Drop>(rule: F, x: u8) -> u8
        requires first { F-Fn.pre rule x }
        requires second { (mid : ℕ) → F-Fn.post rule x mid → F-Fn.pre rule mid }
        ensures { (mid : ℕ) × F-Fn.post rule x mid × F-Fn.post rule mid result }
    {
        let mid = rule(x);
        rule(mid)
    }

    let raise = |n: u8| -> u8
        requires { n < 200 }
        ensures { result ≡ n + 1 }
    { n + 1 };

    twice(raise, price)
}
```

## Claims and what counts as a proof
id: antt_claims
minutes: 16
summary: Read a claim as a shape and build a proof that fits it.
concepts: AnTT, propositions, pairs, alternatives, implication, tactics

In the last lesson you answered a goal with `elim` and a tactic. This page explains what such an answer is made of. AnTT has one idea to learn: **a claim is a type, and a proof is a value of that type.** A proof is checked the way a program’s types are.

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
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌-◌, ◌≡◌, ◌≤◌, ◌<◌, ◌⊎◌, inl, inr, refl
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

The body is done. The contract says two things: the result isn’t larger than the total, and the rest is the same load or one more. As in the last exercise, no default tactic covers `solve`. Replace the `?` with a proof.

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

**Step by step**

1. `specs/Lib.antt` defines `total`, the words that the contracts use. `[]` is the empty list, and `x ∷ rest` is a list whose first item is `x`. `xs ++ ys` joins two lists.
2. `proofs/Invariants.antt` says what stays true in the loop of `sum`: what is added so far, plus the total of the items left, is the total of all. That is the kind of invariant you wrote in the last chapter.
3. `proofs/Lib.antt` proves `total-append`. Its last line adds the lemma to the default tactic, so every goal may use it.

**The lemma, case by case**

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
difficulty: medium
minutes: 20
summary: Prove by induction that a count over a joined list adds up.
concepts: induction, list append, lemmas

Each byte describes a bay, and 0 means free. Two halls are scanned one after the other. Return the number of free bays in both. For `[0, 3, 0]` and `[7, 0]` return 3.

The contract counts the zeros of the joined list. The body and the invariants are done. What’s missing is the lemma that connects the joined list with the two loops.

State and prove `free-append` in `proofs/Lib.antt`, then use it in `default_tactic`. The definition of `free` uses `cond`: `cond (eqb x 0) 1 0` is 1 if `x` is 0, and otherwise 0.

### Hints
- What does `free (xs ++ ys)` equal, for any two lists? Write that as the type of the lemma.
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
    return Problem(slug="free_bays_proof", title='Count free bays in two halls', difficulty="medium",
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

The definition uses the two shapes of a natural number: `zero`, and `suc n`, which is one more than `n`. It says that no rows need no cans, and that row `n + 1` adds `n + 1` cans.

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

**Step by step**

1. Remove `peel` from the last line and run the program. Two goals stay open: the addition `sum + left` might overflow, and the invariant might not survive a pass.
2. Look at what the goals mention: `triangle left` before the pass and `triangle (left - 1)` after it. The definition speaks about `suc n` and `n`. The two forms mean the same, but nothing says so.
3. Write that sentence down as a lemma: for `n` above 0, `triangle n` is `n + triangle (n - 1)`.
4. Prove it by cases. For `zero` the assumption `0 < 0` is impossible, so `absurd` closes the case. For `suc n` the only work is that `suc n - 1` is `n`.

**Current and original values.** In an invariant, `now.left` is the variable’s value at the start of a pass, and `now.args.rows` is the argument as the caller passed it.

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

Not `peel`, but another one. The invariant `sum ≡ triangle row` survives a pass by the definition. The addition could still overflow, though, unless you know that `triangle` never decreases, so that `triangle (row + 1) ≤ triangle rows`. The direction of the loop decides which lemma you need.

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
- In the case for `suc n`, only the argument of `pyramid` differs between the two sides. Which function do you pass to `ap`?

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

1. `triangle` is the definition from chapter 13, where you met it with a loop. It is written for people.
2. The body is written for the machine: one multiplication, whatever the number of rows.
3. `doubled` connects them. Its proof is an induction on numbers, just like the one on lists. The claim is about `2 * triangle n`, so no division gets in the way.
4. The last two answers use the lemma for this call’s `rows`: once for the result, and once to show that the quotient fits in a byte. The names, such as `cans-cast-result-3-goal`, come from the checker’s message: the function, a dash, the name of the open goal, and `-goal`.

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

Work out the first few sums and guess the formula. Then prove it as the lemma `formula` in `proofs/Lib.antt`. The answer at the end of the file already uses the lemma. A loop would pass the checker too, with an invariant. Do it without one. At most 15 rows are allowed, so the result fits in a byte.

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

**Find the limit.** Change the parameter, the result and the final cast to `u16`, and keep 205. The checker now refuses the function. The smallest number for which the trick fails is 1,029: the formula gives 103 and the right answer is 102.

**How to find a magic number.** To divide by `d` with a shift by `k`, start with `2^k / d`, rounded up. A larger `k` makes the error smaller and the product larger. Then prove it, or find out from the counterexample that `k` was too small.

You rarely need to write this yourself, since an optimizing compiler does it for constants. The method is what matters: keep the clear formula as the contract, and let the body be strange.

**Predict** · Would rounding down to 204 work as well?

<details><summary>Show the reasoning</summary>

No. 204 / 2048 is a little less than a tenth, so exact multiples come out too small. For `n = 10` the product is 2,040, and dividing by 2,048 gives 0 where the answer is 1.

</details>

## Find a magic number for weeks
id: magic_sevenths
difficulty: hard
minutes: 18
summary: Choose a multiplier and a shift that divide every byte by seven.
concepts: multiply and shift, counterexamples, rounding

A calendar turns days into full weeks millions of times. A colleague replaced `n / 7` with `(n * 37) >> 8`. It is right for every number of days up to 89 and passed all the tests. The checker rejects it.

Find a multiplier **and** a shift that work for every byte. Keep the `u32` and the form of the expression.

The checker would accept `n / 7` as well. The point of the exercise is to do without it.

### Hints
- Which way does the error go: is the starter’s result too small or too large at the number in the message?
- For a shift by `k`, the multiplier is `2^k / 7`, rounded up. What is it for `k = 8`?
- The multiplier is too large by less than 1, and the error grows with `n`. A larger shift makes that error smaller. Try the next ones and let the checker judge.

### Starter
```rattle
#[total]
pub fn solve(n: u8) -> u8
    ensures { result ≡ n / 7 }
{
    ((n as u32 * 37) >> 8) as u8
}
```

### Solution
```rattle
#[total]
pub fn solve(n: u8) -> u8
    ensures { result ≡ n / 7 }
{
    ((n as u32 * 293) >> 11) as u8
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(n):
    return n // 7

def cases():
    return [dict(zip(['n'], values)) for values in [
        (7,),
        (0,),
        (6,),
        (89,),
        (90,),
        (209,),
        (255,),
    ]]

def build():
    return Problem(slug="magic_sevenths", title='Find a magic number for weeks', difficulty="hard",
                   summary='Choose a multiplier and a shift that divide every byte by seven.',
                   params=['n'], reference=reference, functional_cases=cases)
```

### Editorial
The rounded multipliers are 37 for a shift by 8, 74 for 9, 147 for 10 and 293 for 11. The first two fail from 90 on. With 147 the first failure is at 209, where the formula gives 30 and the answer is 29. Only 293 covers every byte.

Why does it work? 293 / 2048 is larger than a seventh by 3 / 14336. For 255 the extra adds up to about 0.053. The fraction of `n / 7` is at most 6/7, so the next whole number is always at least 0.14 away. The extra never reaches it.

The proof holds for a byte and no further. For `n = 685` this version is wrong too. If you widen the parameter one day, the checker makes you choose again.

```rattle
#[total]
pub fn solve(n: u8) -> u8
    ensures { result ≡ n / 7 }
{
    ((n as u32 * 293) >> 11) as u8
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

The starter forgets the reservation when the payment fails. Read the error, then deal with the `Hold` on every path. Use the methods and leave them unchanged. Their contracts make sure that you can’t commit an unpaid order.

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
        paid: bool,
    }

    impl Hold {
        #[total]
        fn reserve(stock: u8, count: u8, paid: bool) -> Hold
            requires { count ≤ stock }
            ensures { (result.left + result.taken ≡ stock) × (result.taken ≡ count) × (result.paid ≡ paid) }
        {
            Hold { left: stock - count, taken: count, paid }
        }

        #[total]
        fn commit(self) -> u8
            requires { self.paid ≡ true }
            ensures { result ≡ self.left }
        {
            let Hold { left, taken: _, paid: _ } = self;
            left
        }

        #[total]
        fn cancel(self) -> u8
            requires { (self.paid ≡ false) × (self.left + self.taken < 256) }
            ensures { result ≡ self.left + self.taken }
        {
            let Hold { left, taken, paid: _ } = self;
            left + taken
        }
    }

    if order > stock {
        return stock;
    }
    let hold = Hold::reserve(stock, order, paid != 0);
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
        paid: bool,
    }

    impl Hold {
        #[total]
        fn reserve(stock: u8, count: u8, paid: bool) -> Hold
            requires { count ≤ stock }
            ensures { (result.left + result.taken ≡ stock) × (result.taken ≡ count) × (result.paid ≡ paid) }
        {
            Hold { left: stock - count, taken: count, paid }
        }

        #[total]
        fn commit(self) -> u8
            requires { self.paid ≡ true }
            ensures { result ≡ self.left }
        {
            let Hold { left, taken: _, paid: _ } = self;
            left
        }

        #[total]
        fn cancel(self) -> u8
            requires { (self.paid ≡ false) × (self.left + self.taken < 256) }
            ensures { result ≡ self.left + self.taken }
        {
            let Hold { left, taken, paid: _ } = self;
            left + taken
        }
    }

    if order > stock {
        return stock;
    }
    let hold = Hold::reserve(stock, order, paid != 0);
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

The type notices because `Hold` can’t be dropped. The methods that end one are `commit` and `cancel`, and their preconditions decide which of them fits. In one file, a pattern could also take a `Hold` apart. Put the type in a module of its own with private fields, and only its methods can.

The contracts do the arithmetic. `reserve` promises that the two parts add up to the stock. So `cancel` returns exactly the old stock, and the sum fits in a byte.

```rattle
#[total]
pub fn solve(stock: u8, order: u8, paid: u8) -> u8
    ensures { result ≡ cond (eqb paid 0) stock (cond (leb order stock) (stock - order) stock) }
{
    struct Hold {
        left: u8,
        taken: u8,
        paid: bool,
    }

    impl Hold {
        #[total]
        fn reserve(stock: u8, count: u8, paid: bool) -> Hold
            requires { count ≤ stock }
            ensures { (result.left + result.taken ≡ stock) × (result.taken ≡ count) × (result.paid ≡ paid) }
        {
            Hold { left: stock - count, taken: count, paid }
        }

        #[total]
        fn commit(self) -> u8
            requires { self.paid ≡ true }
            ensures { result ≡ self.left }
        {
            let Hold { left, taken: _, paid: _ } = self;
            left
        }

        #[total]
        fn cancel(self) -> u8
            requires { (self.paid ≡ false) × (self.left + self.taken < 256) }
            ensures { result ≡ self.left + self.taken }
        {
            let Hold { left, taken, paid: _ } = self;
            left + taken
        }
    }

    if order > stock {
        return stock;
    }
    let hold = Hold::reserve(stock, order, paid != 0);
    if paid == 0 {
        return hold.cancel();
    }
    hold.commit()
}
```

## Say what a canceled task leaves behind
id: cancel_safety
minutes: 14
summary: Prove what holds when a future is dropped halfway.
concepts: async, cancellation, canceled clause, atomic update

Dropping a future cancels it. Its code stops at the `await` where it was waiting, and nothing after that line runs. If it was never polled, none of its code ran. A timeout does this all the time. If the task had changed half of its data, that half stays.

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

**Break it.** Move `*from -= 1;` above the `await`. Without the checker, one poll would give `(2, 0)`, and one item would have vanished. The checker refuses that version, because the `canceled` clause is false at the `await`.

**Three ways to be safe**

- Do all waiting first, then change everything in one go, as here.
- Work on a copy, and write it back after the last `await`.
- Allow a partial state, and say in `canceled` exactly what it can be. Callers then know what they have to repair.

**Predict** · Would `canceled { from.new + to.new ≡ from.old + to.old }` also reject the broken version?

<details><summary>Show the reasoning</summary>

Yes. At the `await` the sum would be one too small. This clause is weaker than the one in the program, and it might be all that a caller needs: nothing is lost, although it could be in either place.

</details>

## Make a transfer cancel-safe
id: cancel_transfer
difficulty: hard
minutes: 18
summary: Reorder an async transfer until a canceled job changes neither tank.
concepts: async, canceled, ordering, atomic update

A job pours `amount` from one tank into another. It waits for the outlet valve and for the inlet valve. Here the operator changes their mind and drops the job, so both tanks must keep their old levels. `solve` returns the higher of the two.

`pour` promises in its `canceled` clause that a dropped job changes nothing. The starter’s body breaks that promise. Reorder it, wait for both valves, and leave the clauses as they are.

### Hints
- At which two lines can the job stop forever?
- What must be true of both tanks at each of these lines, by the `canceled` clause?
- Do both changes after the last `await`.

### Starter
```rattle
#[total]
pub fn solve(from: u8, to: u8, amount: u8) -> u8
    requires { (amount ≤ from) × (to + amount < 256) }
    ensures { result ≡ max from to }
{
    #[derive(Drop)]
    struct Valve {
        open: bool,
    }

    impl core::future::Future for Valve {
        type Output = ();

        #[total]
        fn poll(&pin mut self, _context: &mut core::task::Context) -> core::task::Poll<()> {
            if self.open {
                return core::task::Poll::Ready(());
            }
            self.open = true;
            core::task::Poll::Pending
        }

        #[total]
        fn finish(pin self) {}
    }

    #[total]
    async fn pour(from: &mut u8, to: &mut u8, amount: u8, outlet: Valve, inlet: Valve)
        requires { (amount ≤ from.old) × (to.old + amount < 256) }
        ensures { (from.new + amount ≡ from.old) × (to.new ≡ to.old + amount) }
        canceled { (from.new ≡ from.old) × (to.new ≡ to.old) }
    {
        outlet.await;
        *from -= amount;
        inlet.await;
        *to += amount;
    }

    let mut a = from;
    let mut b = to;
    {
        let _job = pour(&mut a, &mut b, amount, Valve { open: false }, Valve { open: false });
    }
    if a < b { b } else { a }
}
```

### Solution
```rattle
#[total]
pub fn solve(from: u8, to: u8, amount: u8) -> u8
    requires { (amount ≤ from) × (to + amount < 256) }
    ensures { result ≡ max from to }
{
    #[derive(Drop)]
    struct Valve {
        open: bool,
    }

    impl core::future::Future for Valve {
        type Output = ();

        #[total]
        fn poll(&pin mut self, _context: &mut core::task::Context) -> core::task::Poll<()> {
            if self.open {
                return core::task::Poll::Ready(());
            }
            self.open = true;
            core::task::Poll::Pending
        }

        #[total]
        fn finish(pin self) {}
    }

    #[total]
    async fn pour(from: &mut u8, to: &mut u8, amount: u8, outlet: Valve, inlet: Valve)
        requires { (amount ≤ from.old) × (to.old + amount < 256) }
        ensures { (from.new + amount ≡ from.old) × (to.new ≡ to.old + amount) }
        canceled { (from.new ≡ from.old) × (to.new ≡ to.old) }
    {
        outlet.await;
        inlet.await;
        *from -= amount;
        *to += amount;
    }

    let mut a = from;
    let mut b = to;
    {
        let _job = pour(&mut a, &mut b, amount, Valve { open: false }, Valve { open: false });
    }
    if a < b { b } else { a }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(source, to, amount):
    if amount > source or to + amount > 255:
        raise ValueError("requires amount ≤ from and to + amount < 256")
    return max(source, to)

def cases():
    return [dict(zip(['from', 'to', 'amount'], values)) for values in [
        (9, 4, 5),
        (4, 9, 4),
        (0, 0, 0),
        (255, 0, 255),
        (100, 155, 100),
    ]]

def build():
    return Problem(slug="cancel_transfer", title='Make a transfer cancel-safe', difficulty="hard",
                   summary='Reorder an async transfer until a canceled job changes neither tank.',
                   params=['from', 'to', 'amount'], reference=reference, functional_cases=cases)
```

### Editorial
Every `await` is a place where the function may end without returning. Read each one as a hidden exit, and ask whether the state there is one you would hand to a caller.

The starter is right as long as nobody cancels. If the inlet valve is slow and a timeout drops the job, the water has left one tank and never reached the other. A test that waits for the job to finish wouldn’t show it.

You could also delete both `await`s, and the checker would agree, since a body that never waits can’t be stopped halfway. The clauses say nothing about the valves. That is one more thing a full contract would have to mention.

`solve` proves its result from the `canceled` clause alone. It never looks at the body of `pour`.

```rattle
#[total]
pub fn solve(from: u8, to: u8, amount: u8) -> u8
    requires { (amount ≤ from) × (to + amount < 256) }
    ensures { result ≡ max from to }
{
    #[derive(Drop)]
    struct Valve {
        open: bool,
    }

    impl core::future::Future for Valve {
        type Output = ();

        #[total]
        fn poll(&pin mut self, _context: &mut core::task::Context) -> core::task::Poll<()> {
            if self.open {
                return core::task::Poll::Ready(());
            }
            self.open = true;
            core::task::Poll::Pending
        }

        #[total]
        fn finish(pin self) {}
    }

    #[total]
    async fn pour(from: &mut u8, to: &mut u8, amount: u8, outlet: Valve, inlet: Valve)
        requires { (amount ≤ from.old) × (to.old + amount < 256) }
        ensures { (from.new + amount ≡ from.old) × (to.new ≡ to.old + amount) }
        canceled { (from.new ≡ from.old) × (to.new ≡ to.old) }
    {
        outlet.await;
        inlet.await;
        *from -= amount;
        *to += amount;
    }

    let mut a = from;
    let mut b = to;
    {
        let _job = pour(&mut a, &mut b, amount, Valve { open: false }, Valve { open: false });
    }
    if a < b { b } else { a }
}
```
