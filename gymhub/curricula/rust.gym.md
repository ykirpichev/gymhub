---
id: rust
title: Rust
publish: upload
langs: rust
gpu: false
order: 2.3
---

Learn Rust by building a temperature monitor. Borrow slices, handle missing or malformed input, filter readings with iterators and share work safely between threads. Finish by processing a stream in batches without losing incident history.

- [The Rust Programming Language](https://doc.rust-lang.org/book/): Revisit ownership in chapter 4, traits in chapter 10 and threads in chapter 16.

# 1 · Rust from the first reading
Write a function, trace a move and borrow a slice of a batch.

## Your first Rust function
id: first_reading
minutes: 7
summary: Trace a loop and predict the result before you run it.
concepts: Rust, variables, loops

A freezer sends a batch of signed temperatures every minute. A reading of 0 is real. Your first task is to count readings at or below freezing. You need only familiarity with loops and functions.

**How to study** · Predict the output, then try the next exercise. The board supplies the entry point and compiles your code with Rust 2021. For a local experiment, save the function below in `sensor.rs`, append `fn main() { assert_eq!(freezing(&[3, -2, 0, 7]), 2); }` and run `rustc --edition=2021 sensor.rs && ./sensor`.

```rust
fn freezing(xs: &[i32]) -> usize {
    let mut count = 0;
    for &x in xs {
        if x <= 0 { count += 1; }
    }
    count
}
```

Read the signature from left to right. `fn` defines a function. `xs` borrows a slice of signed 32-bit integers. `usize` is the unsigned type used for sizes. Bindings are immutable by default, so we write `mut` for the counter. The loop receives references. The pattern `&x` copies out each small integer. The last expression supplies the return value. Adding a semicolon there would discard it.

**Trace it** · What does the function return for `[3, -2, 0, 7]` and for an empty batch?

<details><summary>Show the reasoning</summary>

The counter goes 0 → 0 → 1 → 2 → 2. An empty batch skips the loop, so the initialized value 0 is returned.

</details>

## Finish the Rust function
id: rust_syntax
difficulty: easy
minutes: 2
concepts: mutability, expressions

Fill the binding modifier and the final expression. The function sums signed readings.

### Blanks
```rust
fn total(xs: &[i32]) -> i32 {
    let [[mut]] sum = 0;
    for &x in xs { sum += x; }
    [[sum|return sum|return sum;]]
}
```

### Explanation
The assignment needs a mutable binding. A trailing expression without a semicolon returns its value implicitly.

## Who owns the buffer?
id: ownership
minutes: 8
summary: Distinguish moving a vector, copying a number and borrowing a view.
concepts: ownership, borrowing, moves, slices

`vec![...]` creates a `Vec<T>` that owns its storage. Rust drops the vector when its owner goes out of scope. Passing it by value transfers that responsibility. Follow the last use of each name.

```rust
let mut batch = vec![3, -2, 7];
let first = batch[0];
let head = &batch[..2];
println!("{head:?}");
batch.push(9);
let sent = batch;
println!("{first} {}", sent.len());
```

- `first` is an independent `i32` copy. Integer types implement `Copy`.
- `head` borrows the first two elements. The upper bound 2 is exclusive. The shared borrow can end after the first print.
- `push` needs exclusive access and may move the storage. Using `head` again after the push would make the borrow overlap the mutation.
- `sent` now owns the vector. Reading `batch.len()` here would fail to compile. A deliberate `batch.clone()` before the move would copy all the elements.

A function that inspects a batch can accept `&[i32]`. To edit existing elements, accept `&mut [i32]`. To append through a borrow, ask for `&mut Vec<i32>`. A mutable slice has a fixed length.

**Predict** · Can two disjoint halves be edited at the same time?

<details><summary>Show the reasoning</summary>

Yes. `let (a, b) = batch.split_at_mut(2);` before the move produces exclusive references to non-overlapping regions. Each element has one active writer.

</details>

## Repair the borrow
id: last_use
difficulty: easy
minutes: 3
concepts: borrowing, reallocation

```rust
let mut xs = vec![7, 8];
let first = &xs[0];
xs.push(9);
println!("{first}");
```

Keep the original first value and the print after the push. Which single change works?

### Choices
- [ ] Reserve extra capacity before taking the reference.
- [x] Replace the second line with `let first = xs[0];`.
- [ ] Change the second line to `let first = &mut xs[0];`.

### Explanation
The integer is cheap to copy. A live reference still conflicts with the exclusive borrow needed for `push`, even if you know the allocation has room.

## Calibrate a borrowed batch
id: calibrate
difficulty: easy
minutes: 10
concepts: Rust, mutable slices, loops

Raise each reading by 2 degrees, then cap it at 100. Modify the caller’s slice in place. The grader reads it back after your function returns. Input values range from −1000 to 1000.

`[-4, 98, 99]` should become `[-2, 100, 100]`.

### Hints
- Iterating over this slice gives you a mutable reference to each reading.
- Use `*x` to read or assign the integer behind a reference.

### Starter
```rust
fn solve(xs: &mut [i32]) {
    // Update each reading.
}
```

### Solution
```rust
fn solve(xs: &mut [i32]) {
    for x in xs {
        *x = (*x + 2).min(100);
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(xs):
    return [min(x + 2, 100) for x in xs]

def cases():
    return [{"xs": xs} for xs in [
        [], [-4, 98, 99], [100], [-1000, 1000], [0, 0, -2], list(range(90, 106)),
    ]]

def build():
    return Problem(slug="calibrate", title="Calibrate a borrowed batch", difficulty="easy",
                   summary="Rust, mutable slices, loops", params=["xs"], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let xs: Vec<i32> = gym_io::arg(args, 0);
        gym_io::timed(move || { let mut batch = xs; solve(&mut batch); batch })
    }));
}
```

### Editorial
Each iteration borrows one element exclusively. Clamp after adding the offset. Time is linear and extra space is constant.

```rust
fn solve(xs: &mut [i32]) {
    for x in xs {
        *x = (*x + 2).min(100);
    }
}
```

# 2 · Rust values, errors and iterators
Preserve the difference between a missing reading, an invalid packet and a valid zero.

## Return a borrowed value
id: rust_option
minutes: 7
summary: Read Option, match both cases and tie a returned reference to its input.
concepts: Option, lifetimes, pattern matching

If a device can be offline, what should the first reading be? Zero would make an offline freezer look healthy. `Option<T>` is an enum with two variants, `Some(value)` and `None`. A `match` expression must cover every possibility.

```rust
fn label(xs: &[i32]) -> String {
    match xs.first() {
        Some(x) => format!("{x} degrees"),
        None => String::from("offline"),
    }
}
```

The slice’s `first()` returns `Option<&i32>`. The result of `label` is a new owned string. If you want a view into one of **two** inputs, tell Rust how long the caller can use the returned reference.

```rust
fn longer<'a>(a: &'a [i32], b: &'a [i32]) -> &'a [i32] {
    if a.len() >= b.len() { a } else { b }
}
```

The shared lifetime `'a` can be as short as the overlap of the two borrows. The function promises its result is usable for that lifetime. Writing a lifetime never extends an allocation’s life. With just one input reference, Rust can usually infer this relationship.

**Predict** · If `b` belongs to an inner scope, can you keep using the returned slice outside that scope just because `a` is longer?

<details><summary>Show the reasoning</summary>

No. The signature allows a reference to either input. Consume the result inside the scope, or produce an owned copy with `.to_vec()` while the borrow is still valid.

</details>

## Pick the narrowest interface
id: slice_types
difficulty: easy
minutes: 3
concepts: slices, ownership

Match each operation to the least access it requires among the listed choices.

### Match
| Operation | Parameter |
|---|---|
| Compute a minimum | `&[i32]` |
| Sort the existing readings in place | `&mut [i32]` |
| Append to the caller’s vector | `&mut Vec<i32>` |
| Take ownership of the vector for storage | `Vec<i32>` |

### Explanation
A slice carries a location and length. Changing length requires access to the vector itself. Taking the vector by value lets the callee keep its storage.

## Parse a line and propagate errors
id: rust_result
minutes: 9
summary: Use Result and the question mark operator, then build a lazy iterator.
concepts: Result, iterators, closures, parsing

A blank packet and a broken one may require different actions. `Result<T, E>` carries `Ok(value)` or `Err(reason)`. Use a small enum to name the failures you want the caller to distinguish.

```rust
#[derive(Debug)]
enum Fault { Empty, Invalid }

fn decode(line: &str) -> Result<i32, Fault> {
    let s = line.trim();
    if s.is_empty() { return Err(Fault::Empty); }
    let x = s.parse::<i32>().map_err(|_| Fault::Invalid)?;
    Ok(x)
}
```

`&str` borrows UTF-8 text. `parse::<i32>()` chooses the target type. `map_err` changes only the error, and the closure `|_|` ignores its input. The `?` extracts a success or returns early with an error. This keeps malformed input out of the arithmetic.

Once you have numbers, choose whether to borrow or consume them. `xs.iter()` borrows, `xs.iter_mut()` lets you edit, and `xs.into_iter()` on an owned vector takes the elements by value.

```rust
let xs = vec![3, -2, 0, 7];
let total: i32 = xs.iter().copied()
    .filter(|&x| x >= 0)
    .map(|x| x * 2)
    .sum();
```

`copied` turns borrowed integers into values. `filter` tests a reference to each item. `map` takes each surviving item by value. Work begins when `sum` asks for elements. Use `collect::<Vec<_>>()` instead to save the transformed values.

**Predict** · How often is the doubling closure called?

<details><summary>Show the reasoning</summary>

Three times. The zero survives even though it contributes nothing to the sum of 20.

</details>

## Identify the first failure
id: early_exit
difficulty: easy
minutes: 2
concepts: Result, short circuiting

A loop calls `decode(line)?` once per packet in order. The packets are `["0", "oops", "", "5"]`. What leaves the enclosing function?

### Choices
- [ ] `Ok(5)`
- [x] `Err(Fault::Invalid)`
- [ ] `Err(Fault::Empty)`

### Explanation
The first zero parses. The second call fails and `?` returns immediately. The empty packet is never examined.

## Find the first broken packet
id: packet_error
difficulty: medium
minutes: 15
concepts: Rust, Result, parsing

Implement `solve` to sum a slice of decimal strings. Return `Ok(total)` on success or `Err(index)` at the first invalid packet, counting from zero. Empty input sums to zero. Each packet is either an optional minus followed by digits within the range −1000 to 1000, or malformed text that fails Rust’s `parse::<i32>()`. There are at most 1000 packets. Do not trim whitespace.

`["3", "-2"]` gives `Ok(1)`. `["3", "?", "5"]` gives `Err(1)`. The grader displays results as `[1, total]` or `[0, index]`.

### Hints
- Use `xs.iter().enumerate()` for index and packet together.
- Convert a parse failure to its index with `map_err` before using `?`.

### Starter
```rust
fn solve(xs: &[String]) -> Result<i32, usize> {
    Ok(0)
}
```

### Solution
```rust
fn solve(xs: &[String]) -> Result<i32, usize> {
    let mut sum = 0;
    for (i, s) in xs.iter().enumerate() {
        sum += s.parse::<i32>().map_err(|_| i)?;
    }
    Ok(sum)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(xs):
    import re
    for i, s in enumerate(xs):
        if not re.fullmatch(r"-?[0-9]+", s):
            return [0, i]
    return [1, sum(map(int, xs))]

def cases():
    return [{"xs": xs} for xs in [
        [], ["3", "-2"], ["3", "?", "5"], [""], ["0", " 1"], ["7", "x", ""],
        ["-1000", "0", "-03"], ["2", "3", "5a"], ["1000"] * 1000,
    ]]

def build():
    return Problem(slug="packet_error", title="Find the first broken packet", difficulty="medium",
                   summary="Rust, Result, parsing", params=["xs"], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let xs: Vec<String> = gym_io::arg(args, 0);
        gym_io::timed(move || match solve(&xs) {
            Ok(n) => vec![1, n],
            Err(i) => vec![0, i as i32],
        })
    }));
}
```

### Editorial
The index exists only while iterating, so convert the error there. The function reads at most all input bytes once and stores only the running sum and cursor.

```rust
fn solve(xs: &[String]) -> Result<i32, usize> {
    let mut sum = 0;
    for (i, s) in xs.iter().enumerate() {
        sum += s.parse::<i32>().map_err(|_| i)?;
    }
    Ok(sum)
}
```

## Extract the first three alerts
id: alerts
difficulty: medium
minutes: 18
concepts: Rust, iterators, closures

Keep readings strictly above 4. For the first three that qualify, report the excess over 4 in input order. Return as many as exist, including duplicates. Values are within ±1000.

`[3, 5, 4, 9, 5, 20]` gives `[1, 5, 1]`. Use `take(3)` to limit an iterator to three items. Decide where it belongs relative to `filter`.

### Hints
- Filter before limiting the number of outputs.
- Collect into an owned vector so the result can outlive the input.

### Starter
```rust
fn solve(xs: &[i32]) -> Vec<i32> {
    Vec::new()
}
```

### Solution
```rust
fn solve(xs: &[i32]) -> Vec<i32> {
    xs.iter().copied().filter(|&x| x > 4)
        .map(|x| x - 4).take(3).collect()
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(xs):
    return [x - 4 for x in xs if x > 4][:3]

def cases():
    return [{"xs": xs} for xs in [
        [], [4, -1], [3, 5, 4, 9, 5, 20], [4, 4, 4, 5], [6, 6], [9, 8, 7, 6],
        [-1] * 100 + [1000, 10, 20],
    ]]

def build():
    return Problem(slug="alerts", title="Extract the first three alerts", difficulty="medium",
                   summary="Rust, iterators, closures", params=["xs"], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let xs: Vec<i32> = gym_io::arg(args, 0);
        gym_io::timed(move || solve(&xs))
    }));
}
```

### Editorial
The limit counts qualifying readings. The result owns at most three integers. The pipeline takes linear time in the worst case and constant space for this fixed limit.

```rust
fn solve(xs: &[i32]) -> Vec<i32> {
    xs.iter().copied().filter(|&x| x > 4)
        .map(|x| x - 4).take(3).collect()
}
```

# 3 · Rust policies and threads
Separate a rule from the loop that applies it and share work across a scope.

## Give a struct a behavior
id: rust_traits
minutes: 8
summary: Define a trait, implement it for a struct and pass it to a generic function.
concepts: structs, generics, traits

A freezer alarm fires below a threshold. A different alarm might watch a whole interval. The loop only needs to ask one question per reading. Write that requirement as a trait.

```rust
trait Alarm {
    fn fires(&self, x: i32) -> bool;
}

struct Below { limit: i32 }

impl Alarm for Below {
    fn fires(&self, x: i32) -> bool { x < self.limit }
}

fn count<A: Alarm>(xs: &[i32], alarm: &A) -> usize {
    xs.iter().filter(|&&x| alarm.fires(x)).count()
}
```

`Below { limit: 0 }` constructs an instance. `&self` lets each call inspect its configuration. The bound `A: Alarm` requires an implementation. Rust can generate a specialized function for each concrete `A`. A parameter of type `&dyn Alarm` instead lets a caller choose a concrete implementation at runtime through a trait object.

**Trace it** · Why are there two ampersands in the closure?

<details><summary>Show the reasoning</summary>

The iterator yields `&i32`. The filter predicate receives a reference to the iterator item, so it sees `&&i32`. The pattern copies the integer out of both layers. Calling `copied()` before filtering removes one layer.

</details>

## Count excursions with a trait
id: outside_band
difficulty: medium
minutes: 15
concepts: Rust, traits, iterators

Use the supplied generic counter. Implement `Alarm` for `Outside` to count values strictly outside the inclusive interval from `lo` through `hi`. The grader varies both bounds, always with `lo <= hi`. For `[-3, 0, 2, 5]` with limits 0 and 2, the count is 2.

### Hints
- Use the instance fields through `self`.
- Equality with either endpoint is allowed.

### Starter
```rust
trait Alarm {
    fn fires(&self, x: i32) -> bool;
}

struct Outside { lo: i32, hi: i32 }

impl Alarm for Outside {
    fn fires(&self, x: i32) -> bool {
        false
    }
}

fn count<A: Alarm>(xs: &[i32], alarm: &A) -> usize {
    xs.iter().filter(|&&x| alarm.fires(x)).count()
}
```

### Solution
```rust
trait Alarm {
    fn fires(&self, x: i32) -> bool;
}

struct Outside { lo: i32, hi: i32 }

impl Alarm for Outside {
    fn fires(&self, x: i32) -> bool {
        x < self.lo || x > self.hi
    }
}

fn count<A: Alarm>(xs: &[i32], alarm: &A) -> usize {
    xs.iter().filter(|&&x| alarm.fires(x)).count()
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(batch):
    lo, hi, xs = batch
    return sum(not lo <= x <= hi for x in xs)

def cases():
    return [{"batch": batch} for batch in [
        [0, 2, [-3, 0, 2, 5]], [1, 1, [1, 0, 2]], [-5, -1, [-3, 0]],
        [-3, 3, []], [0, 3, [0, 1, 3]], [2, 4, [5, 5, -2, 6]],
    ]]

def build():
    return Problem(slug="outside_band", title="Count excursions with a trait", difficulty="medium",
                   summary="Rust, traits, iterators", params=["batch"], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let batch: (i32, i32, Vec<i32>) = gym_io::arg(args, 0);
        gym_io::timed(move || count(&batch.2, &Outside { lo: batch.0, hi: batch.1 }))
    }));
}
```

### Editorial
The generic function handles the traversal. The policy sees one reading at a time and can reuse its bounds across calls. Time is linear and extra space is constant.

```rust
trait Alarm {
    fn fires(&self, x: i32) -> bool;
}

struct Outside { lo: i32, hi: i32 }

impl Alarm for Outside {
    fn fires(&self, x: i32) -> bool {
        x < self.lo || x > self.hi
    }
}

fn count<A: Alarm>(xs: &[i32], alarm: &A) -> usize {
    xs.iter().filter(|&&x| alarm.fires(x)).count()
}
```

## Borrow data across threads
id: scoped_workers
minutes: 7
summary: Split a batch into disjoint slices and reason about when a worker must finish.
concepts: threads, Send, Sync, borrowing

A worker started with `std::thread::spawn` may outlive its caller. Moving an owned vector into its closure with `move` can solve that problem. Moving a short-lived reference into the closure still leaves a short-lived reference.

```rust
let mut xs = [1, 2, 3, 4];
std::thread::scope(|scope| {
    let (left, right) = xs.split_at_mut(2);
    scope.spawn(move || {
        for x in left { *x *= 2; }
    });
    for x in right { *x += 1; }
});
assert_eq!(xs, [2, 4, 4, 5]);
```

The scope joins outstanding workers before returning. Each half has an exclusive writer. `Send` means a value can safely cross thread boundaries. `Sync` means a shared reference can do so. When workers genuinely need shared mutable state, `Arc<Mutex<T>>` combines shared ownership and synchronized access. Keep the lock guard alive only for the protected operation.

**Predict** · Can the right half finish first?

<details><summary>Show the reasoning</summary>

Yes. Neither computation reads the other half. The final assertion runs after both are done, so either schedule yields the same result. Thread startup can cost more than this small calculation.

</details>

## Choose a safe handoff
id: thread_order
difficulty: medium
minutes: 3
concepts: threads, ownership

A worker must read half of a caller’s stack array without copying it. Which design demonstrates that the array lives long enough?

### Choices
- [ ] Use `thread::spawn` and move the slice reference into its closure.
- [x] Use `thread::scope` inside the array’s lifetime and give the worker a slice.
- [ ] Give a reference to the local array an explicit `'static` annotation.

### Explanation
A scoped worker finishes before its scope exits. Moving a borrow transfers only the reference, and a lifetime annotation cannot keep the array alive.

# 4 · Project — a streaming Rust monitor
Detect transitions, preserve their order and account for every dropped event across the batch.

## Write the state machine first
id: log_design
minutes: 6
summary: Trace a burst of high readings and define exactly when an event occurs.
concepts: state machines, invariants, testing

An alarm fires when a temperature first rises **above 4**. It stays active until the next reading at or below 4. Each batch starts inactive. Logging every high reading would fill the buffer during one long incident. Record just the first index of each incident.

| Index | Reading | Was active? | Action |
|---|---|---|---|
| 0 | 7 | No | Emit 0 |
| 1 | 8 | Yes | Stay active |
| 2 | 4 | Yes | Reset |
| 3 | 5 | No | Emit 3 |
| 4 | 2 | Yes | Reset |

Before processing an element, `active` describes the previous reading or starts false. First decide whether a transition occurred. Then set `active` to the current reading’s status. Keep event detection separate from what happens when storage fills.

**Design check** · If the log is full and a new incident lasts ten readings, how many drops should the monitor report?

<details><summary>Show the reasoning</summary>

One. Continue updating the state even after an insertion fails. Otherwise each high reading can look like a fresh transition.

</details>

## Find every incident start
id: transitions
difficulty: medium
minutes: 15
concepts: Rust, state machines

Return all zero-based positions where a reading above 4 begins a new incident. The first reading can start one. A value at or below 4 resets the alarm. There are at most 10,000 readings.

`[7, 8, 4, 5, 2]` gives `[0, 3]`. Save this detector for the bounded version.

### Hints
- Track a boolean for the previous reading.
- In Rust, `enumerate()` supplies a `usize` index. Convert it with `as i32`.

### Starter
```rust
fn solve(xs: &[i32]) -> Vec<i32> {
    Vec::new()
}
```

### Solution
```rust
fn solve(xs: &[i32]) -> Vec<i32> {
    let mut events = Vec::new();
    let mut active = false;
    for (i, &x) in xs.iter().enumerate() {
        if x > 4 && !active { events.push(i as i32); }
        active = x > 4;
    }
    events
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(xs):
    events = [i for i, x in enumerate(xs) if x > 4 and (i == 0 or xs[i - 1] <= 4)]
    return events

def cases():
    return [{"xs": xs} for xs in [
        [], [4, 4, -1], [7, 8, 4, 5, 2], [5], [8, 8, 8], [0, 5, 4, 9],
        [5, 4] * 4, [5, 4] * 5 + [7, 8, 9], [9, 0] * 100, [4] * 500 + [5],
    ]]

def build():
    return Problem(slug="transitions", title="Find every incident start", difficulty="medium",
                   summary="Rust, state machines", params=["xs"], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let xs: Vec<i32> = gym_io::arg(args, 0);
        gym_io::timed(move || solve(&xs))
    }));
}
```

### Editorial
Use the old state to decide whether to append. Updating the state first would suppress every event. Time is linear with constant space beyond the output.

```rust
fn solve(xs: &[i32]) -> Vec<i32> {
    let mut events = Vec::new();
    let mut active = false;
    for (i, &x) in xs.iter().enumerate() {
        if x > 4 && !active { events.push(i as i32); }
        active = x > 4;
    }
    events
}
```

## Keep four events and count the drops
id: bounded_log
difficulty: hard
minutes: 25
concepts: Rust, arrays, capacity

Process at most 10,000 readings in one pass. Start inactive, record an index on entry into the region above 4, and reset on any reading at or below 4. Keep the first four incident indices. Count each subsequent incident once as a drop.

Return `[drops, ...kept_indices]`. Empty input gives `[0]`. For `[5, 4, 6, 0, 7, 0, 8, 0, 9, 9]` the answer is `[1, 0, 2, 4, 6]`. Use fixed storage while processing, then create the result vector. The grader checks behavior. Review your space usage separately.

**Storage** · Use an array such as `[0; 4]` for the indices. A vector created with `Vec::with_capacity(4)` can still grow beyond its initial capacity.

### Hints
- Write down the invariant `kept + drops = incident starts seen`.
- Never return early just because four positions were saved.
- Copy only the used prefix of the array to the result.

### Starter
```rust
fn solve(xs: &[i32]) -> Vec<i32> {
    Vec::new()
}
```

### Solution
```rust
fn solve(xs: &[i32]) -> Vec<i32> {
    let mut slots = [0; 4];
    let (mut used, mut drops) = (0, 0);
    let mut active = false;
    for (i, &x) in xs.iter().enumerate() {
        if x > 4 && !active {
            if used < slots.len() {
                slots[used] = i as i32;
                used += 1;
            } else {
                drops += 1;
            }
        }
        active = x > 4;
    }
    let mut out = vec![drops];
    out.extend_from_slice(&slots[..used]);
    out
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(xs):
    events = [i for i, x in enumerate(xs) if x > 4 and (i == 0 or xs[i - 1] <= 4)]
    return [max(0, len(events) - 4), *events[:4]]

def cases():
    return [{"xs": xs} for xs in [
        [], [4, 4, -1], [7, 8, 4, 5, 2], [5], [8, 8, 8], [0, 5, 4, 9],
        [5, 4] * 4, [5, 4] * 5 + [7, 8, 9], [9, 0] * 100, [4] * 500 + [5],
        [5, 4, 6, 0, 7, 0, 8, 0, 9, 9], [5, 4] * 5000,
    ]]

def build():
    return Problem(slug="bounded_log", title="Keep four events and count the drops", difficulty="hard",
                   summary="Rust, arrays, capacity", params=["xs"], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let xs: Vec<i32> = gym_io::arg(args, 0);
        gym_io::timed(move || solve(&xs))
    }));
}
```

### Editorial
The fifth incident changes only the drop counter and alarm state. A continuing incident changes neither count. The detector scans once and stores four indices plus a constant amount of state. A split stream would need to carry the active flag and global offset across batches.

```rust
fn solve(xs: &[i32]) -> Vec<i32> {
    let mut slots = [0; 4];
    let (mut used, mut drops) = (0, 0);
    let mut active = false;
    for (i, &x) in xs.iter().enumerate() {
        if x > 4 && !active {
            if used < slots.len() {
                slots[used] = i as i32;
                used += 1;
            } else {
                drops += 1;
            }
        }
        active = x > 4;
    }
    let mut out = vec![drops];
    out.extend_from_slice(&slots[..used]);
    out
}
```

## Carry state across batches
id: stream_state
minutes: 7
summary: Keep the detector alive while each borrowed batch comes and goes.
concepts: Rust, structs, methods, streaming

A real monitor receives many short batches. Consider `[5, 7]`, then an empty batch, then `[6, 4, 9]`. Calling the previous detector independently on each batch would count the 6 as a new incident. A struct can own the state that must survive each call, while a method borrows the next slice only for the time it needs it.

```rust
#[derive(Default)]
struct Cursor {
    next: usize,
}

impl Cursor {
    fn advance(&mut self, xs: &[i32]) -> usize {
        let start = self.next;
        self.next += xs.len();
        start
    }
}

let mut cursor = Cursor::default();
assert_eq!(cursor.advance(&[5, 7]), 0);
assert_eq!(cursor.advance(&[]), 2);
assert_eq!(cursor.advance(&[6, 4, 9]), 2);
```

`Default` initializes the integer field to zero. `&mut self` gives the method exclusive access to the cursor. After each call the caller can discard the slice. Add a boolean field to carry the last reading’s alarm status in the same way. An empty batch changes neither field.

**Predict** · Which two global indices should appear in the log?

<details><summary>Show the reasoning</summary>

Indices 0 and 4. The third batch starts at offset 2 and the last high reading has local index 2. Its global position is 2 + 2.

</details>

## Stream events across batch boundaries
id: stream_log
difficulty: hard
minutes: 22
concepts: Rust, structs, borrowing, streaming

Implement `Monitor::ingest`. The grader constructs one monitor per stream and calls the method once per batch. Return the global start indices for incidents that begin during this call. A reading above 4 starts an incident if the previous reading was at or below 4 or the stream was empty. Keep the detector active until a reading at or below 4 arrives.

The downstream logger handles capacity. Emit **every** new start, retaining only the cursor and status between calls. There are at most 10,000 readings in total. For `[[5, 7], [], [6, 4, 9]]` the grader collects `[[0], [], [4]]`.

### Hints
- Use `self.next` as the index before incrementing it.
- Update `self.active` after checking for a new incident. Leave both fields unchanged for an empty slice.

### Starter
```rust
#[derive(Default)]
struct Monitor {
    next: usize,
    active: bool,
}

impl Monitor {
    fn ingest(&mut self, xs: &[i32]) -> Vec<usize> {
        Vec::new()
    }
}
```

### Solution
```rust
#[derive(Default)]
struct Monitor {
    next: usize,
    active: bool,
}

impl Monitor {
    fn ingest(&mut self, xs: &[i32]) -> Vec<usize> {
        let mut starts = Vec::new();
        for &x in xs {
            if x > 4 && !self.active {
                starts.push(self.next);
            }
            self.active = x > 4;
            self.next += 1;
        }
        starts
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(batches):
    flat = [x for batch in batches for x in batch]
    starts = {i for i, x in enumerate(flat) if x > 4 and (i == 0 or flat[i - 1] <= 4)}
    out, offset = [], 0
    for batch in batches:
        out.append([i for i in range(offset, offset + len(batch)) if i in starts])
        offset += len(batch)
    return out


def cases():
    return [{"batches": batches} for batches in [
        [], [[]], [[5, 7], [], [6, 4, 9]], [[4], [5], [6], [4], [5]],
        [[5, 4] * 6], [[], [-1, 2], [7, 7], [], [9, 1, 5]], [[5, 4]] * 100,
    ]]


def build():
    return Problem(slug="stream_log", title="Stream events across batch boundaries", difficulty="hard",
                   summary="Rust, structs, borrowing, streaming", params=["batches"], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let batches: Vec<Vec<i32>> = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let mut monitor = Monitor::default();
            batches.iter().map(|batch| monitor.ingest(batch)).collect::<Vec<_>>()
        })
    }));
}
```


### Editorial
The monitor owns two scalars. Each incoming slice is borrowed only during the call. Incrementing the cursor once per reading keeps the global position correct across arbitrary batch boundaries. Processing takes linear time and constant memory beyond the output.

```rust
#[derive(Default)]
struct Monitor {
    next: usize,
    active: bool,
}

impl Monitor {
    fn ingest(&mut self, xs: &[i32]) -> Vec<usize> {
        let mut starts = Vec::new();
        for &x in xs {
            if x > 4 && !self.active {
                starts.push(self.next);
            }
            self.active = x > 4;
            self.next += 1;
        }
        starts
    }
}
```
