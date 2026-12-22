---
id: rattle
title: Rattle
publish: upload
langs: rattle
gpu: false
---

Trial.

# 1 · Trial

## Who owns the value now?
id: rust_quick_ownership
minutes: 10
summary: Refresh moves, shared borrows and exclusive borrows with one list of crates.
concepts: Rust refresher, moves, borrowing, references

Rattle takes its ownership rules from Rust. If you know them, skim the table and go on to the exercise. If they’re new, this page is enough for the next chapters, and [Ownership and moves](https://gymhub.dev/gyms/rust/ownership) in the Rust course has many more exercises.

Every value has one owner. When you pass a value to a function, you choose between three deals.

```rattle
fn total(items: &[u8]) -> u8 {
    items.iter().fold(0, |sum, &n| u8::saturating_add(sum, n))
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

## Pass errors up and items along
id: rust_quick_errors
minutes: 10
summary: Refresh Result, the question mark, closures and iterator chains.
concepts: Rust refresher, Result, Option, iterators, closures

Two habits make Rust code short: chains that pass items along, and `?`, which passes errors up. This is the last page of the refresher. For more, see [iterators](https://gymhub.dev/gyms/rust/rust_iterators) and [Result](https://gymhub.dev/gyms/rust/rust_result) in the Rust course.

A sensor sends zeros until it is ready. Take its first real reading, and refuse one above the limit.

```rattle
#[derive(Debug, Drop)]
enum Fault {
    Missing,
    TooBig(u8),
}

fn first_reading(data: &[u8], limit: u8) -> Result<u8, Fault> {
    let value = data.iter().copied().find(|&v| v != 0).ok_or(Fault::Missing)?;
    if value > limit {
        return Err(Fault::TooBig(value));
    }
    Ok(value)
}

#[unconfined]
fn main() {
    println!("{:?}", first_reading(&[0, 7], 9));
    println!("{:?}", first_reading(&[0, 0], 9));
    println!("{:?}", first_reading(&[0, 12], 9));
}
```

**Expected output**

```text
Ok(7)
Err(Missing)
Err(TooBig(12))
```

**Step by step**

1. `data.iter()` visits references, and `copied()` turns them into bytes. `find` runs the closure `|&v| v != 0` until it says `true`, and gives an `Option`.
2. `ok_or(Fault::Missing)` turns `None` into an error, so the type is now `Result<u8, Fault>`.
3. `?` unwraps `Ok(v)` to `v`. On `Err(e)` it returns `Err(e)` from `first_reading` at once.

| You have | You want | Write |
|---|---|---|
| `Option<T>` | A default instead of `None` | `x.unwrap_or(0)` |
| `Option<T>` | An error instead of `None` | `x.ok_or(e)` |
| `Result<T, E>` | The value, or leave with the error | `x?` |
| `Result<T, E>` | Another type of error | `x.map_err(\|e\| ..)` |
| An iterator | Another item for each item | `.map(\|x\| ..)` |
| An iterator | Only some items | `.filter(\|x\| ..)` |
| An iterator | A list | `.collect::<Vec<_>>()` |

A closure such as `|&v| v > limit` is a function that can also use the variables around it. By default it borrows them. With `move` in front it takes them.

**When you need a proof, prefer a loop.** Chains are fine in the practice exercises, which need no invariant. In the proof chapters you will mostly write `for` loops, because it is easier to say what is true between two passes of a loop than inside a chain of closures.

**Predict** · What does `first_reading(&[], 9)` return?

<details><summary>Show the reasoning</summary>

`Err(Missing)`. `find` on an empty slice gives `None`, the same as for a slice of zeros. If callers must tell those two apart, the function needs a third kind of fault.

</details>

## Open a message envelope
id: open_envelope
difficulty: medium
minutes: 12
summary: Validate a header in order and let the question mark carry each failure out.
concepts: Result, question mark, slices, get

A message starts with a version byte and a length byte. The payload follows. Return the largest payload byte, or a code that says what is wrong. Check in this order:

| Problem | Return |
|---|---|
| The version or the length byte is missing | 250 |
| The version isn’t 1 | 251 |
| The payload’s real length differs from the length byte | 252 |
| The payload is empty | 253 |

`[1, 3, 4, 9, 2]` returns 9. Payload bytes in the tests stay below 250.

The outer function is ready. Complete `open`, which returns a `Result`, and use `?` where a step can fail. Don’t index with `[ ]` where the index may be missing.

### Hints
- `message.get(0)` gives an `Option<&u8>`. What turns it into a `Result` with the error 250?
- `message.get(2..)` gives the rest as an optional slice. It is `None` only when fewer than two bytes exist.
- A slice’s `len()` is a `usize`, so compare it with `length as usize`.
- The largest item is `payload.iter().copied().max()`, which is `None` for an empty payload.

### Starter
```rattle
pub fn solve(message: &[u8]) -> u8 {
    fn open(message: &[u8]) -> Result<u8, u8> {
        let version = *message.get(0).ok_or(250u8)?;
        Ok(version)
    }

    match open(message) {
        Ok(peak) => peak,
        Err(code) => code,
    }
}
```

### Solution
```rattle
pub fn solve(message: &[u8]) -> u8 {
    fn open(message: &[u8]) -> Result<u8, u8> {
        let version = *message.get(0).ok_or(250u8)?;
        let length = *message.get(1).ok_or(250u8)?;
        let payload = message.get(2..).ok_or(250u8)?;
        if version != 1 {
            return Err(251);
        }
        if payload.len() != length as usize {
            return Err(252);
        }
        payload.iter().copied().max().ok_or(253u8)
    }

    match open(message) {
        Ok(peak) => peak,
        Err(code) => code,
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(message):
    if len(message) < 2:
        return 250
    if message[0] != 1:
        return 251
    if len(message) - 2 != message[1]:
        return 252
    return max(message[2:], default=253)

def cases():
    return [dict(zip(['message'], values)) for values in [
        ([1, 3, 4, 9, 2],),
        ([],),
        ([2],),
        ([2, 0],),
        ([1, 2, 7],),
        ([1, 1, 7, 8],),
        ([1, 0],),
        ([1, 1, 0],),
        ([3, 9, 1],),
    ]]

def build():
    return Problem(slug="open_envelope", title='Open a message envelope', difficulty="medium",
                   summary='Validate a header in order and let the question mark carry each failure out.',
                   params=['message'], reference=reference, functional_cases=cases)
```

### Editorial
Each step either produces what the next one needs or leaves with a code. The happy path reads from top to bottom, and the order of the checks matches the table.

`[2]` returns 250 and not 251. The version is wrong there too, but the table asks about missing bytes first. When two errors apply at once, the order is part of the specification.

With `message[1]` in place of `get`, the checker would ask you to prove that the index exists. That is often the better design in Rattle, and the next chapters do it. Here a missing byte is an ordinary input, so a `Result` fits.

```rattle
pub fn solve(message: &[u8]) -> u8 {
    fn open(message: &[u8]) -> Result<u8, u8> {
        let version = *message.get(0).ok_or(250u8)?;
        let length = *message.get(1).ok_or(250u8)?;
        let payload = message.get(2..).ok_or(250u8)?;
        if version != 1 {
            return Err(251);
        }
        if payload.len() != length as usize {
            return Err(252);
        }
        payload.iter().copied().max().ok_or(253u8)
    }

    match open(message) {
        Ok(peak) => peak,
        Err(code) => code,
    }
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
Err(TryFromIntError(())) 44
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
3. `!` flips all eight bits, and `count_ones` counts the switches that are on.

| To do this to bit `k` | Write | In a contract |
|---|---|---|
| Turn it on | `x \| (1 << k)` | `bit_or x (2 ^ k)` |
| Turn it off | `x & !(1 << k)` | `bit_and x (255 - 2 ^ k)` for a byte |
| Flip it | `x ^ (1 << k)` | `bit_xor x (2 ^ k)` |
| Test it | `x & (1 << k) != 0` | `bit_and x (2 ^ k)` |

**Three signs change their meaning in a contract.** There `^` is a power, as in `2 ^ place`, and there is no `<<`. A shift left is a multiplication by a power of two, and a shift right is a division by one. The bitwise operators are the functions `bit_and`, `bit_or` and `bit_xor`.

**What must you prove?** Only that the shift is less than 8 for a byte. That is why both functions ask for `place < 8`. The operators `&`, `|`, `^` and `!` never overflow, so they need nothing.

**Predict** · Why can’t `turn_on` use `flags + (1 << place)`?

<details><summary>Show the reasoning</summary>

If the switch is already on, the addition carries into the next bit: `0b0101 + 0b0001` is `0b0110`. Switch 0 goes off and switch 1 goes on. For switch 7 the sum may not even fit, and there the checker stops you.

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

## Total two priced items
id: priced_items
difficulty: medium
minutes: 14
summary: State what a higher-order helper needs from its closure and what it gives back.
concepts: Fn, pre, post, closures

Two items are sold by weight, below 100 units each. A closure turns a weight into a price, one more than the weight. The helper `price_both` calls it for both weights, and `solve` adds the prices.

The starter’s helper calls the closure without the right to do so, and it promises nothing about the prices. Complete its contract. Keep the bodies of `price_both` and the closure as they are.

### Hints
- Run the starter. It has an open goal for each call inside `price_both`. Who can answer them?
- Ask for `F-Fn.pre price a` and `F-Fn.pre price b` in a `requires` clause.
- `solve` needs to know both prices. Give `price_both` an `ensures` clause with `F-Fn.post` for each part of the result.

### Starter
```rattle
#[total]
pub fn solve(first: u8, second: u8) -> u8
    requires { (first < 100) × (second < 100) }
    ensures { result ≡ first + second + 2 }
{
    #[total]
    fn price_both<F: Fn(u8) -> u8 + Drop>(a: u8, b: u8, price: F) -> (u8, u8) {
        (price(a), price(b))
    }

    let price = |weight: u8| -> u8
        requires { weight < 100 }
        ensures { result ≡ weight + 1 }
    { weight + 1 };

    let (x, y) = price_both(first, second, price);
    x + y
}
```

### Solution
```rattle
#[total]
pub fn solve(first: u8, second: u8) -> u8
    requires { (first < 100) × (second < 100) }
    ensures { result ≡ first + second + 2 }
{
    #[total]
    fn price_both<F: Fn(u8) -> u8 + Drop>(a: u8, b: u8, price: F) -> (u8, u8)
        requires { (F-Fn.pre price a) × (F-Fn.pre price b) }
        ensures { (F-Fn.post price a result.0) × (F-Fn.post price b result.1) }
    {
        (price(a), price(b))
    }

    let price = |weight: u8| -> u8
        requires { weight < 100 }
        ensures { result ≡ weight + 1 }
    { weight + 1 };

    let (x, y) = price_both(first, second, price);
    x + y
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(first, second):
    if first >= 100 or second >= 100:
        raise ValueError("requires both weights below 100")
    return first + second + 2

def cases():
    return [dict(zip(['first', 'second'], values)) for values in [
        (3, 8),
        (0, 0),
        (99, 99),
        (99, 0),
        (1, 50),
    ]]

def build():
    return Problem(slug="priced_items", title='Total two priced items', difficulty="medium",
                   summary='State what a higher-order helper needs from its closure and what it gives back.',
                   params=['first', 'second'], reference=reference, functional_cases=cases)
```

### Editorial
The clause `pre` moves the question to the place that can answer it. `price_both` can’t know which weights a closure accepts, and `solve` can: both are below 100.

The clause `post` brings the answer back. Without it, `solve` would know only that `x` and `y` are bytes, so even `x + y` might overflow. With it, the sum is at most 200.

Writing `weight < 100` into `price_both` itself would also satisfy the first goal, for this one closure. The generic form works with any closure and says exactly why the call is allowed.

```rattle
#[total]
pub fn solve(first: u8, second: u8) -> u8
    requires { (first < 100) × (second < 100) }
    ensures { result ≡ first + second + 2 }
{
    #[total]
    fn price_both<F: Fn(u8) -> u8 + Drop>(a: u8, b: u8, price: F) -> (u8, u8)
        requires { (F-Fn.pre price a) × (F-Fn.pre price b) }
        ensures { (F-Fn.post price a result.0) × (F-Fn.post price b result.1) }
    {
        (price(a), price(b))
    }

    let price = |weight: u8| -> u8
        requires { weight < 100 }
        ensures { result ≡ weight + 1 }
    { weight + 1 };

    let (x, y) = price_both(first, second, price);
    x + y
}
```
