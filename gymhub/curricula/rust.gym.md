---
id: rust
title: Rust
publish: upload
langs: rust
gpu: false
order: 2.3
---

Start with a complete Rust program, then use ownership, borrowing, enums and traits to build a metrics processor. Compact slices in place, parse records, group points by key, compute a sliding maximum in amortized O(1) time per point and maintain alert state across batches. Test late samples, overflow and duplicate keys.

The board compiles with `rustc --edition=2021` and the standard library only. Code must build on Rust 1.63.

- [The Rust Programming Language](https://doc.rust-lang.org/book/): Chapters 3–6 (syntax, ownership, structs and enums), 9 (errors), 10 (traits and lifetimes), 16 (concurrency).
- [Rust standard library](https://doc.rust-lang.org/std/): `Vec`, `VecDeque`, `HashMap`, `BTreeMap`, `str`.
- [InfluxDB line protocol](https://docs.influxdata.com/influxdb/v2/reference/syntax/line-protocol/): The full format the parsing lab simplifies.
- [Prometheus alerting rules](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/): How `for` delays a firing alert.

# 1 · Rust syntax and control flow
Read a complete program, then combine expressions, branches and loops to summarize a sensor packet.

## From main to a return value
id: rust_program
minutes: 8
summary: Read a function signature, follow a call and see how a block returns a value.
concepts: Rust, syntax, functions, types, shadowing, expressions

A sensor reads 7 degrees and its calibration offset is −2. The monitor cares about the amount **above** 4 degrees. Here is the whole program.

```rust
fn excess(raw: i32, offset: i32) -> i32 {
    let corrected = raw + offset;
    if corrected > 4 { corrected - 4 } else { 0 }
}

fn main() {
    let raw: i32 = 7;
    let delta = excess(raw, -2); // 5 degrees, 1 above the limit
    println!("excess = {delta}");
    assert_eq!(delta, 1);
}
```

**Follow the call.** Execution starts in `main`. The keyword `fn` declares a function, parentheses hold its parameters and braces delimit its body. Each `name: type` pair gives a parameter its type. The arrow in `-> i32` specifies the result. At the call site, arguments line up by position. Here `raw` gets 7 and `offset` gets −2.

**Read the punctuation.** A `let` statement binds a name to a value. Rust infers `corrected` and `delta` from the arithmetic and the function signature. The compiler still checks their types. A `//` comment runs to the end of the line. The `!` on `println!` marks a macro invocation. It prints `excess = 1` by inserting the value of `delta`. The assertion stops the program if the two values differ.

**Follow the value out.** The condition must be a `bool`. The chosen brace block evaluates to 1 here, and either branch produces an `i32`. The entire `if` is the function's final expression. A trailing semicolon would discard its result and leave the block with the unit value `()`. If the compiler reports “expected `i32`, found `()`”, check the final line of each block. Use `return 0;` when you need to exit early.

| Type | Example | Use in the monitor |
|---|---|---|
| `i32` | `-2` | Signed 32-bit reading |
| `usize` | `5_usize` | Unsigned length or index |
| `f64` | `2.5` | Fractional measurement |
| `bool` | `raw > 4` | True or false condition |
| `char` | `'C'` | One Unicode scalar value |

Rust keeps numeric types distinct. Integer division `5 / 2` yields 2. For a fractional mean, convert before dividing, as in `f64::from(5) / 2.0`. The `::` selects the conversion function `from` on the type `f64`. A dot calls a method on a value, as in `packet.len()` for the length of a packet.

**Run it.** With Rust installed, save the program as `sensor.rs` and run `rustc --edition=2021 sensor.rs && ./sensor`. In a Cargo project, put it in `src/main.rs` and use `cargo run`. The board supplies `main` for coding labs. Keep the starter signature and edit the function body. Later examples can go inside `main`, with blocks on the same page read in order.

## Bindings, arrays and loops
id: rust_loops
minutes: 8
summary: Trace an accumulator, unpack a tuple and stop at the end of a packet.
concepts: Rust, mutability, arrays, tuples, loops, ranges, control flow

A fixed-size packet has room for five readings. The sensor writes −99 at the end of the valid data. Anything after that marker is stale. Compute the sum and count together so a real zero still counts as a sample.

```rust
fn summarize(packet: [i32; 5]) -> (i32, usize) {
    let mut total = 0;
    let mut count = 0;
    for x in packet {
        if x == -99 { break; }
        total += x;
        count += 1;
    }
    (total, count)
}

let packet = [7, -2, 0, -99, 12];
let (sum, count) = summarize(packet);
assert_eq!((sum, count), (5, 3));
```

**Read the shapes.** The type `[i32; 5]` fixes both the element type and the length. The expression `[0; 5]` constructs five zeros. Indices start at zero, so `packet[4]` is 12. An out-of-bounds index panics. A tuple groups values that can have different types. The pattern `(sum, count)` unpacks the returned pair in order.

**Follow the writes.** Bindings are immutable by default. `let mut total = 0;` allows `total += x;`, shorthand here for `total = total + x;`. The return type tells Rust to infer `i32` for the sum and `usize` for the count. Use `==` to compare and `=` to assign.

| Current x | Running (total, count) | Decision |
|---|---|---|
| 7 | (7, 1) | Include |
| −2 | (5, 2) | Include |
| 0 | (5, 3) | Include |
| −99 | (5, 3) | Stop before adding |

`for x in packet` visits values in order. `break` exits the loop, so 12 is never read. `continue` skips just the current iteration. For an index range, `0..5` visits 0 through 4 and `0..=5` includes 5. Use `while` for a condition checked before each pass, or `loop` with an explicit exit.

**Give a transformed value the same name.** A second `let` creates a new binding, called shadowing. It can change the type. Here `mean` starts as a number and ends as formatted text. The guard handles a packet that begins with the marker.

```rust
if count > 0 {
    let mean = f64::from(sum) / count as f64;
    let mean = format!("{mean:.2}");
    assert_eq!(mean, "1.67");
}
```

The `as` cast converts the count to a floating-point number. `format!` builds text in memory and `.2` requests two digits after the decimal point. Both `mean` bindings are local to the braces.

## Total the excess before the stop marker
id: packet_excess
difficulty: easy
minutes: 10
summary: Combine early termination, a threshold and a running total in one pass.
concepts: Rust, arrays, loops, conditions, accumulation

A packet holds five integers. Stop at the first −99. For each earlier reading above 4, add only the amount above 4. A lower reading contributes zero and processing continues. If the marker is absent, process all five values. All inputs are between −1000 and 1000.

For `[7, 2, 6, -99, 20]` the contributions are 3, 0 and 2, so return 5. A marker in the first slot gives 0. The grader supplies `main` and calls `solve` with a new packet each time.

### Hints
- Decide when to stop before checking whether a reading contributes.
- Keep a mutable total outside the loop. Subtract the threshold separately for each qualifying reading.

### Starter
```rust
fn solve(packet: [i32; 5]) -> i32 {
    // Replace this placeholder with your calculation.
    0
}
```

### Solution
```rust
fn solve(packet: [i32; 5]) -> i32 {
    let mut total = 0;
    for x in packet {
        if x == -99 { break; }
        if x > 4 { total += x - 4; }
    }
    total
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(packet):
    end = packet.index(-99) if -99 in packet else len(packet)
    return sum(max(0, x - 4) for x in packet[:end])

def cases():
    return [{"packet": packet} for packet in [
        [7, 2, 6, -99, 20], [-99, 9, 8, 7, 6], [4, 4, -1, 0, -99],
        [5, 5, 5, 5, 5], [-1000, 1000, 4, -100, 6], [9, -99, 8, -99, 7],
        [0, -3, 4, 5, -99], [8, 0, 0, 0, 9],
    ]]

def build():
    return Problem(slug="packet_excess", title="Total the excess before the stop marker", difficulty="easy",
                   summary="Rust, arrays, loops, conditions", params=["packet"], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let packet: Vec<i32> = gym_io::arg(args, 0);
        let packet = packet.try_into().unwrap();
        gym_io::timed(move || solve(packet))
    }));
}
```

### Editorial
After each iteration, `total` holds the excess from the valid prefix seen so far. A low value leaves it unchanged. Only the marker ends the packet. Using `continue` at the marker would let stale values enter the sum. Each slot is visited at most once, with one integer of extra storage.

```rust
fn solve(packet: [i32; 5]) -> i32 {
    let mut total = 0;
    for x in packet {
        if x == -99 { break; }
        if x > 4 { total += x - 4; }
    }
    total
}
```

# 2 · Ownership, slices and optional values
Borrow a batch, identify late samples and compact a time series in place.

## Who owns the buffer?
id: ownership
minutes: 9
summary: Trace a vector from construction through a borrow, a mutation and a move.
concepts: ownership, borrowing, moves, slices, vectors, Copy

The five-slot packet had a fixed length. A live batch grows as readings arrive. `Vec<i32>` is a vector that owns storage for a sequence of integers. In `Vec<T>`, `T` stands for the element type. `vec!` initializes a vector with values. `Vec::new()` creates an empty one, and `batch.push(9)` appends a reading. The expression `&batch[..2]` borrows a view of the first two elements, called a slice.

```rust
let mut batch = vec![3, -2, 7];
let first = batch[0];
let head = &batch[..2];
assert_eq!(head, &[3, -2]);
batch.push(9);
let sent = batch;
assert_eq!(first, 3);
assert_eq!(sent.len(), 4);
```

| Line | What survives the operation? |
|---|---|
| `let first = batch[0];` | An `i32` implements `Copy`. The integer now exists independently in both places. |
| `let head = &batch[..2];` | The vector still owns all three elements. The shared reference sees indices 0 and 1. |
| `batch.push(9);` | The last use of `head` has passed. The vector can now grow, even if growth relocates the elements. |
| `let sent = batch;` | Ownership moves to `sent`. The allocation stays in place. The old name can no longer access it. |

**Read a compiler error as a timeline.** Insert `println!("{head:?}");` after the push. The `:?` requests debug formatting for the slice. Rust rejects the program because this later use keeps the shared borrow live across an operation that needs exclusive access. Print before the push, or take a fresh slice afterward. Reserving space cannot change the borrowing rule.

**Choose who cleans up.** When `sent` leaves scope, Rust drops the vector and releases its storage. Passing the vector to a function by value also moves it. If both sides need independent vectors, `batch.clone()` before the move copies the elements. If a function only needs to read them, a borrow avoids that copy. The next lesson applies this to arbitrary batch lengths.

## Repair the borrow
id: last_use
difficulty: easy
minutes: 3
concepts: borrowing, reallocation

```rust
let mut xs = vec![7, 8];
let first = &xs[0];
xs.push(9);
println!("{}", first);
```

This fails to compile. Keep the print after the push. Which single change compiles and prints 7?

### Choices
- [ ] Call `xs.reserve(1)` before taking the reference.
- [x] Replace the second line with `let first = xs[0];`.
- [ ] Change the second line to `let first = &mut xs[0];`.
- [ ] Add `'static` to the type of `first`.

### Explanation
Copying the `i32` ends the dependency on the vector. Reserving capacity makes the push safe at runtime, but the borrow checker reasons about types, not capacity, so the shared borrow still conflicts with `push`.

## Read and edit a borrowed slice
id: first_reading
minutes: 9
summary: Read reference types and patterns, then update elements through an exclusive borrow.
concepts: Rust, slices, references, dereferencing, loops, mutable borrows

A fixed array and a growable vector can use the same counting function. A slice reference `&[i32]` carries a location and a length. The caller owns the elements. The function can inspect any contiguous part, including an empty one.

```rust
fn freezing(xs: &[i32]) -> usize {
    let mut count = 0;
    for &x in xs {
        if x <= 0 { count += 1; }
    }
    count
}

let array = [3, -2, 0, 7];
let mut batch = vec![3, -2, 0, 7];
assert_eq!(freezing(&array), 2);
assert_eq!(freezing(&batch[1..3]), 2);
assert_eq!(freezing(&batch[..0]), 0);
```

**Three roles for `&`.** In the parameter type, `&[i32]` describes a shared reference. At the call site, `&array` borrows the array, which Rust can view as a slice. In `for &x in xs`, the loop receives each item as `&i32`. The pattern `&x` unpacks that reference and copies the integer into `x`. Equivalently, write `for r in xs` and compare `*r <= 0`. The `*` follows the reference to its value.

**Change the access, keep the storage.** The counter moved through 0 → 0 → 1 → 2 → 2 without modifying the array. To change the caller’s readings, borrow the relevant region exclusively.

```rust
fn shift(xs: &mut [i32], offset: i32) {
    for x in xs {
        *x += offset;
    }
}

shift(&mut batch[1..3], 2);
assert_eq!(batch, [3, 0, 2, 7]);
assert_eq!(freezing(&batch), 1);
```

Each `x` now has type `&mut i32`. Assignment through `*x` writes directly into the vector. `let mut batch` permits borrowing the local vector mutably, while `&mut [i32]` gives the function permission to edit its elements. The function has no `->` result because it returns `()`. Its effect is visible in the caller.

You can have multiple shared borrows or one exclusive borrow of the same region at a time. A mutable slice still has a fixed length. A function that appends needs access to the vector itself, for example `fn append(xs: &mut Vec<i32>, x: i32) { xs.push(x); }`.

The next examples also use `i64` for 64-bit timestamps. A pair `(i64, i64)` can hold a timestamp and a reading. Both integers implement `Copy`, so the pair does too.

## Pick the parameter type
id: slice_types
difficulty: easy
minutes: 3
concepts: slices, ownership

Match each function to the narrowest parameter that lets it do its job.

### Match
| Function | Parameter |
|---|---|
| `fn p99(xs: ?) -> i64` computes a percentile from a sorted batch | `&[i64]` |
| `fn sort_batch(xs: ?)` sorts readings in place | `&mut [i64]` |
| `fn drop_late(xs: ?)` removes some readings | `&mut Vec<i64>` |
| `fn enqueue(xs: ?)` stores the batch in a queue | `Vec<i64>` |

### Explanation
Sorting reorders elements without changing the length, so a mutable slice is enough. Removing elements changes the length, which only the vector can do.

## Sum deviations from a target
id: rust_syntax
difficulty: easy
minutes: 3
concepts: mutability, references, expressions

The loop binds `reading` to a reference. Complete the function so it sums the absolute differences from a target without changing the batch. For `[3, -2, 0]` and target 1, the differences are 2, 3 and 1. Use `.abs()` for absolute value. Assume all intermediate results fit in `i32`.

### Blanks
```rust
fn deviation(xs: &[i32], target: i32) -> i32 {
    let [[mut]] sum = 0;
    for reading in xs {
        let value: i32 = [[*reading|reading.to_owned()|reading.clone()]];
        sum += (value - target).abs();
    }
    [[sum|return sum|return sum;]]
}
```

### Explanation
`reading` has type `&i32`. Dereferencing copies its integer into `value`. Only the local sum changes. The final expression returns 6 for this batch and 0 for an empty slice.

## Match enums and optional readings
id: rust_option
minutes: 8
summary: Destructure variants, handle missing data and decide whether a result should borrow or own.
concepts: enums, Option, match, pattern matching, if let

A tuple stores several values together. An enum selects one variant at a time. A live sensor can carry a reading, while an offline sensor has no number to report.

```rust
enum Status {
    Online(i32),
    Offline,
}

fn display(status: Status) -> String {
    match status {
        Status::Online(x) if x > 4 => format!("high {x}"),
        Status::Online(x) => format!("{x} degrees"),
        Status::Offline => String::from("offline"),
    }
}

assert_eq!(display(Status::Online(0)), "0 degrees");
assert_eq!(display(Status::Online(7)), "high 7");
assert_eq!(display(Status::Offline), "offline");
```

The return type `String` holds owned text. Both `format!` and `String::from` construct that type. A `match` tries arms from top to bottom. The pattern to the left of `=>` selects a variant and binds any data inside it. The optional `if` guard narrows the first arm. Even a guarded arm that handles most readings needs a fallback for the rest. The compiler checks coverage and requires compatible result types.

**Use an existing enum when the only distinction is presence.** Rust provides `Option<T>` with variants `Some(T)` and `None`. A slice's `first()` returns `Option<&i32>` here. This makes the empty case explicit without reserving an integer as a marker.

```rust
fn first_status(xs: &[i32]) -> Status {
    match xs.first() {
        Some(&x) => Status::Online(x),
        None => Status::Offline,
    }
}

assert_eq!(display(first_status(&[])), "offline");
assert_eq!(display(first_status(&[0])), "0 degrees");
```

The outer `Some` pattern selects the present case and the inner `&x` copies the integer, just as in the slice loop. The result owns its number. To handle only the present case, `if let Some(x) = xs.first() { println!("{x}"); }` skips an empty slice. If absence needs its own response, keep both arms visible.

**Remember the newest timestamp.** The first point in a batch has no predecessor. Use `None` until a real timestamp arrives. The pattern `&(ts, _)` copies the timestamp from a borrowed pair and ignores its reading.

```rust
let mut newest: Option<i64> = None;
for &(ts, _) in &[(4, 30), (2, 31), (7, 32)] {
    match newest {
        Some(n) if ts <= n => println!("{ts} is late"),
        _ => newest = Some(ts),
    }
}
assert_eq!(newest, Some(7));
```

The wildcard `_` matches both the initial `None` and any `Some` that failed the guard. The second point prints `2 is late`. It leaves the stored timestamp at 4. Even `i64::MIN` is a valid first timestamp, so a numeric minimum would make an ambiguous starting value.

## Count retransmitted points
id: count_late
difficulty: easy
minutes: 8
concepts: Rust, slices, borrowing

Borrow a slice of `(timestamp, value)` points. Count each point whose timestamp is less than or equal to the largest timestamp seen earlier in the batch. These points are retransmissions. The caller retains ownership of the slice.

`[(1, 5), (3, 5), (2, 9), (3, 1), (4, 1)]` has 2: `(2, 9)` and `(3, 1)` arrive after 3.

### Hints
- Keep the largest timestamp seen so far in an `Option<i64>`. The first point is never late.
- `for &(ts, _) in points` copies each tuple out of the borrowed slice.

### Starter
```rust
fn solve(points: &[(i64, i64)]) -> usize {
    0
}
```

### Solution
```rust
fn solve(points: &[(i64, i64)]) -> usize {
    let mut newest: Option<i64> = None;
    let mut late = 0;
    for &(ts, _) in points {
        match newest {
            Some(n) if ts <= n => late += 1,
            _ => newest = Some(ts),
        }
    }
    late
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


def reference(points):
    late, newest = 0, None
    for ts, _ in points:
        if newest is not None and ts <= newest:
            late += 1
        else:
            newest = ts
    return late


def cases():
    fixed = [
        [], [[7, 1]], [[1, 5], [3, 5], [2, 9], [3, 1], [4, 1]], [[2, 0], [2, 0], [2, 0]],
        [[-9223372036854775808, 1], [-9223372036854775808, 2], [9223372036854775807, 3]],
        [[5, 0], [4, 0], [3, 0], [6, 0]],
    ]
    rng = random.Random(4)
    rand = [[rng.randrange(-20, 20), 0] for _ in range(500)]
    return [{"points": p} for p in fixed] + [{"points": rand, "_name": "500 shuffled points"}]


def build():
    return Problem(slug="count_late", title="Count retransmitted points", difficulty="easy",
                   summary="Rust, slices, borrowing", params=["points"], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let points: Vec<(i64, i64)> = gym_io::arg(args, 0);
        gym_io::timed(move || solve(&points) as i64)
    }));
}
```

### Editorial
`&[(i64, i64)]` borrows the points for the call; the caller still owns the vector. Starting from `None` instead of `i64::MIN` matters: a first point at `i64::MIN` would otherwise count as late. This is the rule the compaction lab uses to drop late points.

```rust
fn solve(points: &[(i64, i64)]) -> usize {
    let mut newest: Option<i64> = None;
    let mut late = 0;
    for &(ts, _) in points {
        match newest {
            Some(n) if ts <= n => late += 1,
            _ => newest = Some(ts),
        }
    }
    late
}
```

## Apply a calibration offset
id: calibrate
difficulty: easy
minutes: 10
concepts: Rust, mutable slices, loops

Mutate the caller’s slice in place. Add 2 to every element and cap each result at 100. The grader reads the same slice after your function returns. Inputs range from −1000 to 1000.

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
    return Problem(slug="calibrate", title="Apply a calibration offset", difficulty="easy",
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

## Trace the compaction
id: compact_trace
minutes: 5
summary: One run of the write-index loop, step by step, and the bug that compares with the wrong point.
concepts: in-place algorithms, invariants

To shrink a vector in place, read each element once, write retained elements into the front of the same vector and call `truncate(w)` to discard the unused tail.

Compact `[(1,5), (2,5), (3,5), (2,8), (4,8)]` with the rules of the next lab: drop late points, then keep only the first and last point of each run of equal values. `w` is the write index. `prev` is the last accepted point, held back until we know whether it ends its run.

| r | point | decision | written so far | w | prev |
|---|---|---|---|---|---|
| 0 | (1,5) | first point: write it | (1,5) | 1 | (1,5), written |
| 1 | (2,5) | same value: hold | (1,5) | 1 | (2,5), held |
| 2 | (3,5) | same value: hold | (1,5) | 1 | (3,5), held |
| 3 | (2,8) | 2 ≤ 3: late, skip | (1,5) | 1 | (3,5), held |
| 4 | (4,8) | new value: write held (3,5), then (4,8) | (1,5) (3,5) (4,8) | 3 | (4,8), written |

At the end `prev` is already written, so `truncate(3)` gives `[(1,5), (3,5), (4,8)]`. Writes never get ahead of reads: `w <= r` when row `r` starts and `w <= r + 1` when it ends (the table shows `w` after each row). A write at `r` only touches slots up to `r`, which the loop has already read.

**The failure case.** A tempting shortcut checks lateness against `points[w - 1]`, the last point *written*. At r = 3 that is `(1,5)`, so `(2,8)` looks on time and the output becomes `[(1,5), (3,5), (2,8), (4,8)]`, with time going backwards. The held points (2,5) and (3,5) were accepted even though they weren't written.

## Compact a time series in place
id: compact_series
difficulty: medium
minutes: 25
concepts: Rust, mutable borrows, in-place algorithms

Compact a mutable slice of `(timestamp, value)` points in place using the following rules.

1. **Drop late points.** A point whose timestamp is not greater than the last accepted point's timestamp is a retransmission. Drop it. Late points take no further part.
2. **Deadband.** Among the accepted points, a run of consecutive equal values keeps only its **first and last** point, so a chart still draws the flat segment with the right length. A run of one point keeps that point.

Modify the vector in place with O(1) extra memory. Timestamps and values are `i64`. The grader reads the vector back.

`[(1, 5), (2, 5), (3, 5), (4, 7), (4, 9), (5, 7)]` becomes `[(1, 5), (3, 5), (4, 7), (5, 7)]`: `(4, 9)` is late, so `(4, 7)` and `(5, 7)` form one run.

### Hints
- Keep a write index. Everything before it is final.
- Remember the previous accepted point and whether you already wrote it. When the value changes, the previous point closes its run.
- Late detection compares with the last **accepted** timestamp, which may belong to a point the deadband removed.

### Starter
```rust
fn solve(points: &mut Vec<(i64, i64)>) {
    // Compact `points` in place.
}
```

### Solution
```rust
fn solve(points: &mut Vec<(i64, i64)>) {
    let mut w = 0;
    let mut prev: Option<(i64, i64)> = None;
    let mut prev_written = false;
    for r in 0..points.len() {
        let p = points[r];
        if let Some(q) = prev {
            if p.0 <= q.0 {
                continue;
            }
            if p.1 == q.1 {
                prev = Some(p);
                prev_written = false;
                continue;
            }
            if !prev_written {
                points[w] = q;
                w += 1;
            }
        }
        points[w] = p;
        w += 1;
        prev = Some(p);
        prev_written = true;
    }
    if let Some(q) = prev {
        if !prev_written {
            points[w] = q;
            w += 1;
        }
    }
    points.truncate(w);
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


def reference(points):
    accepted = []
    for ts, v in points:
        if not accepted or ts > accepted[-1][0]:
            accepted.append([ts, v])
    out = []
    for i, p in enumerate(accepted):
        first = i == 0 or accepted[i - 1][1] != p[1]
        last = i == len(accepted) - 1 or accepted[i + 1][1] != p[1]
        if first or last:
            out.append(p)
    return out


def rand(seed, n):
    rng = random.Random(seed)
    ts, pts = 0, []
    for _ in range(n):
        ts += rng.choice([-2, 0, 1, 1, 1, 3])
        pts.append([ts, rng.choice([0, 0, 1, 2])])
    return pts


def cases():
    fixed = [
        [], [[5, 1]], [[1, 5], [2, 5]], [[1, 5], [2, 5], [3, 5]],
        [[1, 5], [2, 5], [3, 5], [4, 7], [4, 9], [5, 7]],
        [[1, 1], [2, 2], [3, 1], [4, 2]],
        [[3, 0], [2, 1], [1, 2], [3, 3]],
        [[1, 4], [1, 4], [1, 4]],
        [[-5, 1], [-3, 1], [0, 1], [7, 2], [7, 3], [8, 2], [9, 2]],
        [[1, -9223372036854775808], [2, 9223372036854775807], [3, 9223372036854775807]],
    ]
    return [{"points": p} for p in fixed] + [{"points": rand(s, 300), "_name": f"random {s}"} for s in range(8)] + [
        {"points": rand(99, 200_000), "_name": "200k points"}]


def build():
    return Problem(slug="compact_series", title="Compact a time series in place", difficulty="medium",
                   summary="Rust, mutable borrows, in-place algorithms", params=["points"], reference=reference,
                   functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let points: Vec<(i64, i64)> = gym_io::arg(args, 0);
        gym_io::timed(move || { let mut v = points; solve(&mut v); v })
    }));
}
```

### Editorial
The difficulty is that "is this the last point of its run" depends on the next accepted point, which you haven't seen yet. Hold the previous accepted point back: when the value changes or the input ends, write it if it wasn't already written as the first of its run.

Writes never overtake reads (each accepted point is written at most once, after it was read), so overwriting `points[w]` never destroys a point you still need. One pass, O(1) extra memory, then `truncate`. `retain` alone can't express this, because keeping a point depends on its neighbors.

A common bug compares the late-point timestamp with `points[w - 1]`, the last **written** point. A run's middle points are accepted but not written, so `(1,5) (2,5) (3,5) (2,8)` would wrongly accept `(2, 8)`.

```rust
fn solve(points: &mut Vec<(i64, i64)>) {
    let mut w = 0;
    let mut prev: Option<(i64, i64)> = None;
    let mut prev_written = false;
    for r in 0..points.len() {
        let p = points[r];
        if let Some(q) = prev {
            if p.0 <= q.0 {
                continue;
            }
            if p.1 == q.1 {
                prev = Some(p);
                prev_written = false;
                continue;
            }
            if !prev_written {
                points[w] = q;
                w += 1;
            }
        }
        points[w] = p;
        w += 1;
        prev = Some(p);
        prev_written = true;
    }
    if let Some(q) = prev {
        if !prev_written {
            points[w] = q;
            w += 1;
        }
    }
    points.truncate(w);
}
```

# 3 · Structs, errors and iterators
Model a sensor, return useful errors and parse a line of metrics.

## Store configuration and state in a struct
id: rust_structs
minutes: 8
summary: Construct a record, borrow text and choose a method receiver for each operation.
concepts: structs, impl, methods, String, str, self

A sensor has a name and a calibration offset. A tuple could store both, but names make the meaning of each field clear. A `struct` defines the fields. An `impl` block groups functions and methods for that type.

```rust
struct Sensor {
    name: String,
    offset: i32,
}

impl Sensor {
    fn new(name: &str) -> Self {
        Self { name: name.to_owned(), offset: 0 }
    }

    fn adjust(&mut self, delta: i32) {
        self.offset += delta;
    }

    fn report(&self, raw: i32) -> String {
        let corrected = raw + self.offset;
        format!("{} = {corrected}", self.name)
    }
}

let mut inlet = Sensor::new("inlet");
inlet.adjust(-2);
assert_eq!(inlet.report(7), "inlet = 5");
assert_eq!(inlet.report(0), "inlet = -2");
```

**Trace the text.** A string literal such as `"inlet"` provides a borrowed UTF-8 string slice, `&str`. An owned `String` can grow and moves like a vector. `name.to_owned()` copies the text once so the sensor can keep it after the input borrow ends. Pass `&some_string` to a parameter of type `&str` to lend existing text. Both string types measure `.len()` in bytes. Use `.chars()` to iterate over Unicode scalar values.

**Read the receiver.** `Self` means `Sensor` inside this block. Lowercase `self` names the instance. Rust borrows the receiver automatically for a method call.

| Call | Equivalent form | Access |
|---|---|---|
| `Sensor::new("inlet")` | An associated function with no receiver | Constructs a value |
| `inlet.adjust(-2)` | `Sensor::adjust(&mut inlet, -2)` | Changes the stored offset |
| `inlet.report(7)` | `Sensor::report(&inlet, 7)` | Reads the same offset on every call |

A method taking `self` by value would consume this sensor. For example, `fn into_name(self) -> String { self.name }` could hand the caller the existing name without allocating another string.

## Parse a line and propagate errors
id: rust_result
minutes: 10
summary: Translate a parser error with match, then use map_err and the question mark operator.
concepts: Result, parsing, closures, error propagation, enumerate

An absent reading and an unreadable packet call for different responses. In `Result<T, E>`, the success variant `Ok(value)` holds a value of type `T`. The failure variant `Err(reason)` holds an error of type `E`. Start by writing out the two paths.

```rust
#[derive(Debug, PartialEq)]
enum Fault { Empty, Invalid }

fn decode(line: &str) -> Result<i32, Fault> {
    let s = line.trim();
    if s.is_empty() { return Err(Fault::Empty); }
    let x = match s.parse::<i32>() {
        Ok(value) => value,
        Err(_) => return Err(Fault::Invalid),
    };
    Ok(x)
}

assert_eq!(decode(" 0 "), Ok(0));
assert_eq!(decode("  "), Err(Fault::Empty));
assert_eq!(decode("3x"), Err(Fault::Invalid));
```

`#[derive(Debug, PartialEq)]` asks the compiler to generate formatting and equality implementations for the assertions. `trim()` borrows the text between leading and trailing whitespace. The `::<i32>` on `parse` specifies the desired type. The parser returns its own error type, so the `Err(_)` arm ignores those details and returns the sensor's error instead. The successful arm gives `x` its integer value.

**Add context to a failure.** A caller that reads two lines may need to know which sensor failed. Preserve the name and the original fault in a tuple.

```rust
fn difference(a: &str, b: &str) -> Result<i32, (String, Fault)> {
    let left = decode(a).map_err(|e| (String::from("inlet"), e))?;
    let right = decode(b).map_err(|e| (String::from("outlet"), e))?;
    Ok(left - right)
}

assert_eq!(difference("3", "-2"), Ok(5));
assert_eq!(difference("3", "?"), Err((String::from("outlet"), Fault::Invalid)));
```

Read the first line of the body in three steps. `decode` returns a `Result<i32, Fault>`. The method `map_err` applies the small function `|e| (String::from("inlet"), e)` only on failure. This **closure** takes one argument between the bars and produces a pair. Finally, `?` extracts a successful integer or immediately returns the error from `difference`. If the first line fails, the second is never parsed. Here we assume the difference fits in `i32`.

**Scale to a batch.** When the source is a list, use the packet position as context. The method `iter()` borrows each element and `enumerate()` pairs it with a zero-based `usize` index.

```rust
let packets = ["3", "?", "7"];
for (i, line) in packets.iter().enumerate() {
    let result = decode(line).map_err(|_| i);
    println!("{result:?}");
}
```

Here `|_| i` ignores the fault and uses the current index from the loop. Without `?` the loop prints all three results, `Ok(3)`, `Err(1)` and `Ok(7)`. In the lab, decide where to stop and return the index instead. Parse directly to enforce the lab's stricter whitespace rule.

## Trace two different failures
id: early_exit
difficulty: easy
minutes: 3
concepts: Result, short circuiting, closures

`decode` trims whitespace, returns `Err(Fault::Empty)` for empty text and `Err(Fault::Invalid)` for a malformed integer. The function below adds a sensor name to each failure. What does `difference("  ", "oops")` return?

```rust
fn difference(a: &str, b: &str) -> Result<i32, (String, Fault)> {
    let left = decode(a).map_err(|e| (String::from("inlet"), e))?;
    let right = decode(b).map_err(|e| (String::from("outlet"), e))?;
    Ok(left - right)
}
```

### Choices
- [ ] `Err((String::from("outlet"), Fault::Invalid))`
- [x] `Err((String::from("inlet"), Fault::Empty))`
- [ ] `Err(Fault::Empty)`

### Explanation
Trimming leaves the inlet empty. The first `map_err` attaches the inlet name before `?` returns the pair. The outlet is never parsed. A bare fault would have the wrong error type.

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

## Follow an item through an iterator
id: rust_iterators
minutes: 10
summary: Translate a loop into a lazy pipeline and track the type each closure receives.
concepts: closures, iterators, filter, map, collect, ownership

The monitor needs the sum of doubled nonnegative readings. Start with the loop so you can see when each operation runs.

```rust
let xs = vec![3, -2, 0, 7];
let floor = 0;
let mut total = 0;
for &x in &xs {
    if x >= floor { total += x * 2; }
}
assert_eq!(total, 20);
```

The same calculation can describe the selection, transformation and reduction separately. The closure `|&x| x >= floor` borrows `floor` from its surroundings. The closure `|x| x * 2` needs only its argument.

```rust
let doubled = xs.iter().copied()
    .filter(|&x| x >= floor)
    .map(|x| x * 2);

let sum: i32 = doubled.sum();
assert_eq!(sum, total);
assert_eq!(xs.len(), 4);
```

| Stage | Type passed on | What happens to the input |
|---|---|---|
| `xs.iter()` | `&i32` | Borrow each element |
| `.copied()` | `i32` | Copy one integer at a time |
| `.filter(...)` | `i32` | Test a reference to the item and keep 3, 0 and 7 |
| `.map(...)` | `i32` | Take each survivor by value and yield 6, 0 and 14 |
| `.sum()` | `i32` | Consume the iterator and return 20 |

**Read the table one item at a time.** Creating `doubled` performs no multiplications. The first request from `sum` produces 6. The next skips −2 and produces 0. The third produces 14. No intermediate vector is needed. Once `sum` consumes `doubled`, build a new iterator to traverse `xs` again.

**Place the limit deliberately.** `take(n)` stops requesting items after receiving `n` of them. `collect` builds a collection, and the annotation `Vec<_>` lets Rust infer the element type.

```rust
let a: Vec<_> = xs.iter().copied().take(2).filter(|&x| x >= floor).collect();
let b: Vec<_> = xs.iter().copied().filter(|&x| x >= floor).take(2).collect();
assert_eq!(a, [3]);
assert_eq!(b, [3, 0]);
```

The first pipeline spends one of its two slots on −2. The second keeps looking until it finds the zero. Both leave the vector usable. To edit the original elements choose `xs.iter_mut()` on a mutable vector. To transfer ownership of the items, use `xs.into_iter()` on the owned vector. That distinction matters for `Vec<String>`, whose elements cannot be implicitly copied.

## Extract the first three alerts
id: alerts
difficulty: medium
minutes: 18
concepts: Rust, iterators, closures

Use a filter, transformation and limit to return the first three values strictly above 4, subtracting 4 from each. Preserve order and duplicates. If fewer than three values qualify, return all qualifying results. Inputs are within ±1000.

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

## Look up a tag value
id: parse_field
difficulty: medium
minutes: 15
concepts: Rust, Option, Result, split_once

Tags arrive as `key=value` pairs joined by commas: `host=a,shard=12,retry=-1`. Write `solve(tags, key)`:

- `Err(i)` if pair `i` (0-based) has no `=`. Check every pair, even after the key was found.
- `Err(i)` if pair `i` is the **first** pair named `key` and its value doesn't parse as `i64`.
- Otherwise `Ok(Some(value))` for the first pair named `key`, or `Ok(None)` if no pair has that name.

An empty `tags` string has no pairs. Later pairs with the same key are not parsed.

`("host=a,shard=12", "shard")` gives `Ok(Some(12))`. `("host=a,shard=12", "zone")` gives `Ok(None)`. `("host=7,oops,shard=1", "host")` gives `Err(1)`: `host` is found and parses, but checking continues and pair 1 has no `=`. `("host=a,oops,shard=1", "host")` gives `Err(0)`, because `a` is not a number. The grader shows `[1, value]`, `[0]` or `[-1, index]`.

### Hints
- `pair.split_once('=')` returns `Option<(&str, &str)>`. `.ok_or(i)?` turns a missing `=` into `Err(i)` and returns.
- `v.parse::<i64>().map_err(|_| i)?` does the same for a bad number.
- Keep `found: Option<i64>` and fill it only while it is `None`.

### Starter
```rust
fn solve(tags: &str, key: &str) -> Result<Option<i64>, usize> {
    Ok(None)
}
```

### Solution
```rust
fn solve(tags: &str, key: &str) -> Result<Option<i64>, usize> {
    if tags.is_empty() {
        return Ok(None);
    }
    let mut found = None;
    for (i, pair) in tags.split(',').enumerate() {
        let (k, v) = pair.split_once('=').ok_or(i)?;
        if k == key && found.is_none() {
            found = Some(v.parse::<i64>().map_err(|_| i)?);
        }
    }
    Ok(found)
}
```

### Files
```python file=problem.py
import re

from gymkit.spec import Problem


def reference(tags, key):
    if tags == "":
        return [0]
    found = None
    for i, pair in enumerate(tags.split(",")):
        if "=" not in pair:
            return [-1, i]
        k, v = pair.split("=", 1)
        if k == key and found is None:
            if not re.fullmatch(r"[+-]?[0-9]+", v) or not -2**63 <= int(v) < 2**63:
                return [-1, i]
            found = int(v)
    return [0] if found is None else [1, found]


def cases():
    fixed = [
        ("host=a,shard=12", "shard"), ("host=a,shard=12", "zone"), ("host=7,oops,shard=1", "host"),
        ("host=a,oops,shard=1", "host"),
        ("", "host"), ("shard=", "shard"), ("shard=+7", "shard"), ("shard= 7", "shard"),
        ("shard=1,shard=x", "shard"), ("shard=x,shard=1", "shard"), ("a=1,b=2,", "a"),
        ("x=9223372036854775807", "x"), ("x=9223372036854775808", "x"), ("=5", ""),
        ("k=1=2", "k"), ("Host=1", "host"), ("a=b,c", "zzz"),
    ]
    assert reference("host=7,oops,shard=1", "host") == [-1, 1]
    assert reference("host=a,oops,shard=1", "host") == [-1, 0]
    return [{"tags": t, "key": k} for t, k in fixed]


def build():
    return Problem(slug="parse_field", title="Look up a tag value", difficulty="medium",
                   summary="Rust, Option, Result, split_once", params=["tags", "key"], reference=reference,
                   functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let tags: String = gym_io::arg(args, 0);
        let key: String = gym_io::arg(args, 1);
        gym_io::timed(move || match solve(&tags, &key) {
            Ok(Some(v)) => vec![1, v],
            Ok(None) => vec![0],
            Err(i) => vec![-1, i as i64],
        })
    }));
}
```

### Editorial
Three outcomes, three types: `Option` says "maybe absent", `Result` says "maybe broken", and `Result<Option<_>, _>` says both without inventing a sentinel value. `ok_or` and `map_err` convert each failure into the index, and `?` returns it. `"k=1=2"` splits at the first `=`, so the value `1=2` fails to parse. A trailing comma makes an empty last pair, which has no `=`.

```rust
fn solve(tags: &str, key: &str) -> Result<Option<i64>, usize> {
    if tags.is_empty() {
        return Ok(None);
    }
    let mut found = None;
    for (i, pair) in tags.split(',').enumerate() {
        let (k, v) = pair.split_once('=').ok_or(i)?;
        if k == key && found.is_none() {
            found = Some(v.parse::<i64>().map_err(|_| i)?);
        }
    }
    Ok(found)
}
```

## Trace one line through the parser
id: line_trace
minutes: 5
summary: The intermediate values for one good line, and why the first error wins.
concepts: parsing, Result, error ordering

The next lab parses `measurement,tags fields timestamp`. Here is one good line, stage by stage:

```text
cpu,zone=b,host=a usage=0.5,n=3i 1700
```

| Stage | Value |
|---|---|
| `split(' ')` | `["cpu,zone=b,host=a", "usage=0.5,n=3i", "1700"]` |
| measurement, raw tags | `"cpu"`, `["zone=b", "host=a"]` |
| tags, sorted | `[("host","a"), ("zone","b")]` |
| fields | `usage` → `0.5` (no `i`: f64), `n` → `"3"` after `strip_suffix('i')` → `3i64` → `3.0` |
| fields, sorted | `[("n",3.0), ("usage",0.5)]` |
| timestamp | `1700` |

**Parse at string boundaries.** `split_once` and `strip_suffix` return slices at valid UTF-8 boundaries. Indexing a string with hand-computed byte offsets can panic if a boundary cuts through a character. `.ok_or(i)?` turns a missing part into an indexed failure, while `.map_err(|_| i)?` translates a parsing failure. For an expensive error value, `ok_or_else` builds it only when needed.

A successful float parse can still produce infinity or NaN. Check `is_finite()` before aggregation. Integer parsing accepts `+5` but rejects surrounding spaces, underscores and out-of-range values.

Every stage borrows from `line` until the final `Point` copies the strings it keeps.

**The failure case.** `cpu,host=a,host=b usage=x 1e3` has three problems: a repeated tag, a bad field and a bad timestamp. Checking left to right, the parser returns `Tag(1)` and never looks at the rest. A parser that collects all parts first and validates the timestamp first would return `Timestamp` and send the operator to the wrong column. Note `1e3` is a valid `f64` but not an `i64`.

## Parse a metrics line
id: line_protocol
difficulty: hard
minutes: 40
concepts: Rust, Result, enums, parsing, strings

Write `parse(line)` for a simplified InfluxDB-style line protocol:

```text
cpu,host=a,region=eu usage=0.64,steal=12i 1700000000
```

The line has exactly three parts separated by single spaces: measurement with tags, fields, and timestamp. Return `Ok(Point)` or the **first** error, checking left to right:

- `Shape`: not exactly three space-separated parts, any part empty, or empty measurement.
- `Tag(i)`: tag number `i` (0-based) is not `key=value` with exactly one `=` and non-empty key and value, or repeats an earlier tag key.
- `Field(name)`: a field has no `=` or an empty key (`name` is then the whole field text), repeats an earlier key, or has a bad value. A value ending in `i` is an `i64` (`12i`, `-3i`), otherwise an `f64` that must be finite.
- `Timestamp`: the third part is not an `i64`.

Return tags and fields **sorted by key**, the integer fields converted to `f64`. Use `str::parse` for numbers.

### Hints
- `line.split(' ')` keeps empty parts, so a double space produces an empty part. That is what you want here.
- `split_once('=')` splits at the first `=`. Check the value for a second one.
- `strip_suffix('i')` returns `Some(rest)` only for the integer form.
- Collect into a `Vec`, then check for duplicates while you go, with a `HashSet<&str>` that borrows from `line`.

### Starter
```rust
#[derive(Debug, PartialEq)]
enum LineError {
    Shape,
    Tag(usize),
    Field(String),
    Timestamp,
}

struct Point {
    measurement: String,
    tags: Vec<(String, String)>,
    fields: Vec<(String, f64)>,
    timestamp: i64,
}

fn parse(line: &str) -> Result<Point, LineError> {
    Err(LineError::Shape)
}
```

### Solution
```rust
use std::collections::HashSet;

#[derive(Debug, PartialEq)]
enum LineError {
    Shape,
    Tag(usize),
    Field(String),
    Timestamp,
}

struct Point {
    measurement: String,
    tags: Vec<(String, String)>,
    fields: Vec<(String, f64)>,
    timestamp: i64,
}

fn parse(line: &str) -> Result<Point, LineError> {
    let parts: Vec<&str> = line.split(' ').collect();
    if parts.len() != 3 || parts.iter().any(|p| p.is_empty()) {
        return Err(LineError::Shape);
    }
    let mut head = parts[0].split(',');
    let measurement = head.next().unwrap_or("");
    if measurement.is_empty() {
        return Err(LineError::Shape);
    }
    let mut tags = Vec::new();
    let mut seen = HashSet::new();
    for (i, tag) in head.enumerate() {
        match tag.split_once('=') {
            Some((k, v)) if !k.is_empty() && !v.is_empty() && !v.contains('=') && seen.insert(k) => {
                tags.push((k.to_string(), v.to_string()));
            }
            _ => return Err(LineError::Tag(i)),
        }
    }
    let mut fields = Vec::new();
    let mut seen = HashSet::new();
    for field in parts[1].split(',') {
        let (k, v) = match field.split_once('=') {
            Some((k, v)) if !k.is_empty() => (k, v),
            _ => return Err(LineError::Field(field.to_string())),
        };
        if !seen.insert(k) {
            return Err(LineError::Field(k.to_string()));
        }
        let value = match v.strip_suffix('i') {
            Some(int) => int.parse::<i64>().ok().map(|n| n as f64),
            None => v.parse::<f64>().ok().filter(|x| x.is_finite()),
        };
        match value {
            Some(x) => fields.push((k.to_string(), x)),
            None => return Err(LineError::Field(k.to_string())),
        }
    }
    let timestamp = parts[2].parse::<i64>().map_err(|_| LineError::Timestamp)?;
    tags.sort();
    fields.sort_by(|a, b| a.0.cmp(&b.0));
    Ok(Point { measurement: measurement.to_string(), tags, fields, timestamp })
}
```

### Files
```python file=problem.py
import random
import re

from gymkit.spec import Problem

FLOAT = re.compile(r"[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?|[+-]?(?i:inf|infinity|nan)")
INT = re.compile(r"[+-]?[0-9]+")
I64 = (-(1 << 63), (1 << 63) - 1)


def as_i64(text):
    if not INT.fullmatch(text):
        return None
    n = int(text)
    return n if I64[0] <= n <= I64[1] else None


def reference(line):
    parts = line.split(" ")
    if len(parts) != 3 or any(p == "" for p in parts):
        return ["shape"]
    head = parts[0].split(",")
    if head[0] == "":
        return ["shape"]
    tags, seen = [], set()
    for i, tag in enumerate(head[1:]):
        k, eq, v = tag.partition("=")
        if not eq or not k or not v or "=" in v or k in seen:
            return ["tag", i]
        seen.add(k)
        tags.append([k, v])
    fields, seen = [], set()
    for field in parts[1].split(","):
        k, eq, v = field.partition("=")
        if not eq or not k:
            return ["field", field]
        if k in seen:
            return ["field", k]
        seen.add(k)
        if v.endswith("i"):
            n = as_i64(v[:-1])
            value = None if n is None else float(n)
        else:
            value = float(v) if FLOAT.fullmatch(v) else None
            if value is not None and (value != value or value in (float("inf"), float("-inf"))):
                value = None
        if value is None:
            return ["field", k]
        fields.append([k, value])
    ts = as_i64(parts[2])
    if ts is None:
        return ["timestamp"]
    return ["ok", head[0], sorted(tags), sorted(fields, key=lambda f: f[0]), ts]


ATOMS = ["cpu", "mem", "host=a", "host=b", "dc=eu", "=x", "k=", "a=b=c", "x", "usage=0.5", "idle=12i",
         "load=-3e2", "n=+7i", "bad=1.2.3", "n=9223372036854775807i", "n=9223372036854775808i", "f=inf",
         "f=.5", "f=5.", "f=1e", "g=0", "usage=1"]


def rand(seed):
    rng = random.Random(seed)
    head = ",".join([rng.choice(["cpu", "mem", ""])] + rng.sample(ATOMS, rng.randrange(3)))
    fields = ",".join(rng.choice(ATOMS) for _ in range(rng.randrange(1, 4)))
    ts = rng.choice(["1700000000", "-1", "0", "17e8", "9223372036854775808", "+5", "x"])
    sep = rng.choice([" ", " ", " ", "  "])
    return {"line": head + sep + fields + " " + ts}


def cases():
    lines = [
        "cpu,host=a,region=eu usage=0.64,steal=12i 1700000000",
        "cpu usage=1 0",
        "cpu,region=eu,host=a z=1,a=2i -1700000000",
        "cpu usage=1",
        "cpu usage=1 1 2",
        "cpu  usage=1 1",
        ",host=a usage=1 1",
        "cpu, usage=1 1",
        "cpu,host=a,host=b usage=1 1",
        "cpu,host=a,dc usage=1 1",
        "cpu,host=a,dc=x=y usage=1 1",
        "cpu usage 1",
        "cpu =3 1",
        "cpu a=1,a=2 1",
        "cpu a=1,b=1.2.3 1",
        "cpu a=12i3 1",
        "cpu a=9223372036854775807i 1",
        "cpu a=9223372036854775808i 1",
        "cpu a=-9223372036854775808i 1",
        "cpu a=inf 1",
        "cpu a=NaN 1",
        "cpu a=1e308,b=-.5,c=7. 1",
        "cpu a=1e309 1",
        "cpu a=i 1",
        "cpu a= 1",
        "cpu a=1 9223372036854775808",
        "cpu a=1 1.0",
        "cpu,host=a,dc a=1,a=2 x",
        "cpu,é=ü température=21.5 1",
        "",
    ]
    return [{"line": l} for l in lines] + [{**rand(s), "_name": f"random {s}"} for s in range(150)]


def build():
    return Problem(slug="line_protocol", title="Parse a metrics line", difficulty="hard",
                   summary="Rust, Result, enums, parsing, strings", params=["line"], reference=reference,
                   functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

use gym_io::Json;

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let line: String = gym_io::arg(args, 0);
        gym_io::timed(move || match parse(&line) {
            Ok(p) => Json::Arr(vec![
                Json::Str("ok".into()),
                Json::Str(p.measurement),
                Json::Arr(p.tags.into_iter().map(|(k, v)| Json::Arr(vec![Json::Str(k), Json::Str(v)])).collect()),
                Json::Arr(p.fields.into_iter().map(|(k, v)| Json::Arr(vec![Json::Str(k), Json::Float(v)])).collect()),
                Json::Int(p.timestamp),
            ]),
            Err(LineError::Shape) => Json::Arr(vec![Json::Str("shape".into())]),
            Err(LineError::Tag(i)) => Json::Arr(vec![Json::Str("tag".into()), Json::Int(i as i64)]),
            Err(LineError::Field(k)) => Json::Arr(vec![Json::Str("field".into()), Json::Str(k)]),
            Err(LineError::Timestamp) => Json::Arr(vec![Json::Str("timestamp".into())]),
        })
    }));
}
```

### Editorial
Structure the parser exactly like the spec: split, then walk each part left to right and return the first error. Two `HashSet<&str>` borrow keys straight from `line`, so duplicate checks allocate no strings; `insert` returns `false` for a repeat, which folds the check into the match guard.

The details graded here:

- `split(' ')` (not `split_whitespace`) so that a double space is a shape error rather than silently accepted.
- `split_once('=')` plus `!v.contains('=')` for tags. Fields allow `=` only once too, because `a=b=c` then fails to parse as a number.
- `strip_suffix('i')` for integers. `"9223372036854775808i"` overflows `i64` and is an error, never a wrap.
- `"inf"` and `"NaN"` parse as `f64`. `is_finite()` rejects them, and also `1e309`, which parses to infinity.
- Sorting tags and fields gives the canonical series key a time-series database uses to find the series.

The whole parse is linear in the line length plus the sort.

```rust
use std::collections::HashSet;

#[derive(Debug, PartialEq)]
enum LineError {
    Shape,
    Tag(usize),
    Field(String),
    Timestamp,
}

struct Point {
    measurement: String,
    tags: Vec<(String, String)>,
    fields: Vec<(String, f64)>,
    timestamp: i64,
}

fn parse(line: &str) -> Result<Point, LineError> {
    let parts: Vec<&str> = line.split(' ').collect();
    if parts.len() != 3 || parts.iter().any(|p| p.is_empty()) {
        return Err(LineError::Shape);
    }
    let mut head = parts[0].split(',');
    let measurement = head.next().unwrap_or("");
    if measurement.is_empty() {
        return Err(LineError::Shape);
    }
    let mut tags = Vec::new();
    let mut seen = HashSet::new();
    for (i, tag) in head.enumerate() {
        match tag.split_once('=') {
            Some((k, v)) if !k.is_empty() && !v.is_empty() && !v.contains('=') && seen.insert(k) => {
                tags.push((k.to_string(), v.to_string()));
            }
            _ => return Err(LineError::Tag(i)),
        }
    }
    let mut fields = Vec::new();
    let mut seen = HashSet::new();
    for field in parts[1].split(',') {
        let (k, v) = match field.split_once('=') {
            Some((k, v)) if !k.is_empty() => (k, v),
            _ => return Err(LineError::Field(field.to_string())),
        };
        if !seen.insert(k) {
            return Err(LineError::Field(k.to_string()));
        }
        let value = match v.strip_suffix('i') {
            Some(int) => int.parse::<i64>().ok().map(|n| n as f64),
            None => v.parse::<f64>().ok().filter(|x| x.is_finite()),
        };
        match value {
            Some(x) => fields.push((k.to_string(), x)),
            None => return Err(LineError::Field(k.to_string())),
        }
    }
    let timestamp = parts[2].parse::<i64>().map_err(|_| LineError::Timestamp)?;
    tags.sort();
    fields.sort_by(|a, b| a.0.cmp(&b.0));
    Ok(Point { measurement: measurement.to_string(), tags, fields, timestamp })
}
```

# 4 · Collections and lifetimes
Tie returned views to their inputs and group points using borrowed map keys.

## Return a view without copying
id: rust_lifetimes
minutes: 9
summary: Compare an inferred lifetime with a named one and decide when the caller needs ownership.
concepts: lifetimes, borrowing, slices, elision, ownership

The monitor can inspect just the first two readings of a large batch. Returning a slice avoids allocating or copying its contents.

```rust
fn preview(xs: &[i32]) -> &[i32] {
    &xs[..xs.len().min(2)]
}

let batch = vec![3, 5, 7];
assert_eq!(preview(&batch), &[3, 5]);
assert_eq!(preview(&[]), &[]);
```

There is one input reference, so Rust can infer which borrow the output depends on. This is **lifetime elision**. The full signature is `fn preview<'a>(xs: &'a [i32]) -> &'a [i32]`. The name `'a` describes the span over which the reference must remain valid. It costs no runtime storage.

**Two possible sources.** Now return the longer of two slices. With two input references, the compiler needs the relationship spelled out. Both inputs must remain valid for the time the caller uses the result.

```rust
fn longer<'a>(a: &'a [i32], b: &'a [i32]) -> &'a [i32] {
    if a.len() >= b.len() { a } else { b }
}

let saved;
{
    let temporary = vec![8, 9];
    let view = longer(&batch, &temporary);
    saved = view.to_vec();
}
assert_eq!(saved, [3, 5, 7]);
```

The two vectors can live for different lengths of time. `'a` can fit inside the overlap. Inside the braces both vectors are alive, so the caller can read `view`. After the closing brace, `temporary` is gone. Replacing `saved = view.to_vec()` with `saved = view` would make the last assertion fail to compile, even though this batch wins the comparison. Callers rely on the signature, which permits either input to win.

**Choose the contract.** Process a view inside the shared lifetime to avoid copying. If data must survive both inputs, return an owned vector or move an input into the function. A lifetime annotation cannot make local storage live longer. The same limit applies when sending work to a thread.

## Maps that borrow
id: rust_collections
minutes: 8
summary: HashMap vs BTreeMap, the entry API, borrowed keys and Euclidean division.
concepts: HashMap, BTreeMap, entry API, lifetimes, integer division

`HashMap` is O(1) expected per operation and iterates in an arbitrary order. `BTreeMap` is O(log n) and iterates sorted by key, which is what you want when the output must be ordered.

The entry API does lookup and insert in one step:

```rust
use std::collections::HashMap;

let names = [String::from("cpu"), String::from("gpu"), String::from("cpu")];
let mut count: HashMap<&str, u64> = HashMap::new();
for name in &names {
    *count.entry(name.as_str()).or_insert(0) += 1;
}
assert_eq!(count.get("cpu"), Some(&2));
```

`use` brings `HashMap` into scope. The key is a text slice and the count is an unsigned 64-bit integer. `entry` locates the key. `or_insert(0)` initializes a missing count and returns a mutable reference either way. The `*` updates that slot directly.

Keys can **borrow** from the input. `HashMap<&str, u64>` above stores no strings: each key points into `names`. The compiler checks that `count` doesn't outlive `names`. Clone to `String` only for what you return.

Integer division truncates toward zero: `-7 / 60 == 0`. To put timestamp −7 in the bucket that starts at −60, use `div_euclid`: `(-7i64).div_euclid(60) * 60 == -60`. `rem_euclid` is the matching non-negative remainder.

## Fill in the entry
id: entry_api
difficulty: easy
minutes: 2
concepts: entry API, HashMap

Complete the line that counts each status code.

### Blanks
```rust
let mut by_status: HashMap<u16, usize> = HashMap::new();
for s in statuses {
    *by_status.[[entry]](s).[[or_insert]](0) += 1;
}
```

### Explanation
`entry(key)` gives a handle to the slot, and `or_insert(0)` returns `&mut usize` to the existing or new value.

## Roll points up into buckets
id: rollup
difficulty: medium
minutes: 25
concepts: Rust, BTreeMap, lifetimes, aggregation

Downsample raw points before storage. Each point is `(series, timestamp, value)`. Bucket `b` of width `w` covers timestamps `[b, b + w)` with `b` a multiple of `w` (so a negative timestamp −7 with `w = 60` falls in the bucket starting at −60).

Return one `Bucket` per (series, bucket start) that has points, ordered by series then start, with the count, minimum and maximum value. Input order is arbitrary. There can be 300 000 points across a few thousand series. Key your map with string slices borrowed from the input, and allocate one `String` per output bucket, not per point.

### Hints
- `BTreeMap<(&str, i64), (usize, i64, i64)>` iterates in exactly the output order.
- `ts.div_euclid(w) * w` is the bucket start for negative timestamps too.
- `entry(...).or_insert((0, i64::MAX, i64::MIN))` gives a neutral starting aggregate.

### Starter
```rust
struct Bucket {
    series: String,
    start: i64,
    count: usize,
    min: i64,
    max: i64,
}

fn solve(points: &[(String, i64, i64)], width: i64) -> Vec<Bucket> {
    Vec::new()
}
```

### Solution
```rust
use std::collections::BTreeMap;

struct Bucket {
    series: String,
    start: i64,
    count: usize,
    min: i64,
    max: i64,
}

fn solve(points: &[(String, i64, i64)], width: i64) -> Vec<Bucket> {
    let mut agg: BTreeMap<(&str, i64), (usize, i64, i64)> = BTreeMap::new();
    for (series, ts, value) in points {
        let start = ts.div_euclid(width) * width;
        let a = agg.entry((series.as_str(), start)).or_insert((0, i64::MAX, i64::MIN));
        a.0 += 1;
        a.1 = a.1.min(*value);
        a.2 = a.2.max(*value);
    }
    agg.into_iter()
        .map(|((series, start), (count, min, max))| Bucket { series: series.to_string(), start, count, min, max })
        .collect()
}
```

### Files
```python file=problem.py
import random
from collections import defaultdict

from gymkit.spec import Problem


def reference(points, width):
    agg = defaultdict(list)
    for series, ts, value in points:
        agg[(series, ts // width * width)].append(value)
    return [[s, b, len(v), min(v), max(v)] for (s, b), v in sorted(agg.items())]


def big(seed, n=300_000, width=60):
    rng = random.Random(seed)
    names = [f"node{i}.cpu.{k}" for i in range(500) for k in ("user", "sys", "idle", "steal")]
    return {"points": [[rng.choice(names), rng.randrange(-3600, 86_400), rng.randrange(-1000, 1000)] for _ in range(n)],
            "width": width}


def cases():
    fixed = [
        ([], 60),
        ([["a", 0, 5], ["a", 59, 7], ["a", 60, 1]], 60),
        ([["a", -7, 5], ["a", -60, 3], ["a", -61, 9], ["a", 0, 1]], 60),
        ([["b", 10, 1], ["a", 10, 2], ["B", 10, 3]], 60),
        ([["a", 5, -9223372036854775808], ["a", 6, 9223372036854775807]], 10),
        ([["x", 1, 4], ["x", 1, 4], ["x", 2, 4]], 1),
        ([["x", 1000, 1], ["x", -1000, 2]], 7),
    ]
    return [{"points": p, "width": w} for p, w in fixed] + [{**big(3, 3000, 15), "_name": "3k points"},
                                                           {**big(4), "_name": "300k points"}]


def build():
    return Problem(slug="rollup", title="Roll points up into buckets", difficulty="medium",
                   summary="Rust, BTreeMap, lifetimes, aggregation", params=["points", "width"], reference=reference,
                   functional_cases=cases, performance_case=big, time_limit_ms={"rust": 600})
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

use gym_io::Json;

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let points: Vec<(String, i64, i64)> = gym_io::arg(args, 0);
        let width: i64 = gym_io::arg(args, 1);
        gym_io::timed(move || {
            Json::Arr(solve(&points, width).into_iter().map(|b| Json::Arr(vec![
                Json::Str(b.series), Json::Int(b.start), Json::Int(b.count as i64), Json::Int(b.min), Json::Int(b.max),
            ])).collect())
        })
    }));
}
```

### Editorial
The map key `(&str, i64)` borrows each series name from `points`, so the hot loop does no allocation; the 300 000-point case clones about 30 000 strings instead of 300 000. A `BTreeMap` iterates in (series, start) order, so there's no separate sort. `HashMap` plus a final sort of the buckets is equally valid and faster when there are many points per bucket.

`ts / width * width` puts −7 in bucket 0. `div_euclid` floors for a positive width. Seeding the aggregate with `i64::MAX` and `i64::MIN` works even when a value is itself one of the extremes.

O(n log b) for n points and b buckets.

```rust
use std::collections::BTreeMap;

struct Bucket {
    series: String,
    start: i64,
    count: usize,
    min: i64,
    max: i64,
}

fn solve(points: &[(String, i64, i64)], width: i64) -> Vec<Bucket> {
    let mut agg: BTreeMap<(&str, i64), (usize, i64, i64)> = BTreeMap::new();
    for (series, ts, value) in points {
        let start = ts.div_euclid(width) * width;
        let a = agg.entry((series.as_str(), start)).or_insert((0, i64::MAX, i64::MIN));
        a.0 += 1;
        a.1 = a.1.min(*value);
        a.2 = a.2.max(*value);
    }
    agg.into_iter()
        .map(|((series, start), (count, min, max))| Bucket { series: series.to_string(), start, count, min, max })
        .collect()
}
```

# 5 · Traits and streaming state
Apply interchangeable alarm rules and maintain a sliding maximum with a deque.

## Make the alarm rule generic
id: rust_traits
minutes: 10
summary: Turn a concrete method into a trait and use a bound to write one counter for several rules.
concepts: structs, generics, traits, trait bounds, dynamic dispatch

A closure works well for a local filter. A configurable alarm also needs a name, stored settings and a rule that several callers can reuse. Start with the one operation every alarm must provide.

```rust
trait Alarm {
    fn fires(&self, x: i32) -> bool;
}

struct Below { limit: i32 }
struct Equal { target: i32 }

impl Alarm for Below {
    fn fires(&self, x: i32) -> bool { x < self.limit }
}

impl Alarm for Equal {
    fn fires(&self, x: i32) -> bool { x == self.target }
}
```

The semicolon in the trait declares a required method. Each `impl Alarm for ...` supplies a body. Both methods inspect their own settings through `&self`. The caller can now ask any alarm about a reading without knowing which fields it has.

```rust
fn count<A: Alarm>(xs: &[i32], alarm: &A) -> usize {
    xs.iter().filter(|&&x| alarm.fires(x)).count()
}

let xs = [-2, 0, 0, 7];
let cold = Below { limit: 0 };
let zero = Equal { target: 0 };
assert_eq!(count(&xs, &cold), 1);
assert_eq!(count(&xs, &zero), 2);
```

**Read the bound.** `<A>` introduces a type parameter. Adding `: Alarm` requires that type to implement the trait, so the compiler knows `alarm.fires(x)` is available. Rust infers `A = Below` for the first call and `A = Equal` for the second. It can generate specialized code for each concrete type. This is static dispatch.

**Read the pattern.** This time `iter()` yields `&i32` directly. The filter borrows each item for its test, so the closure receives `&&i32`. The pattern `&&x` copies the integer through both layers. Inserting `.copied()` before the filter would leave just one layer.

**Choose at runtime.** A single collection can hold references to different alarms through a trait object. A call through `&dyn Alarm` uses dynamic dispatch to select the implementation for that value.

```rust
let rules: [&dyn Alarm; 2] = [&cold, &zero];
let hits: Vec<_> = rules.iter().map(|rule| rule.fires(0)).collect();
assert_eq!(hits, [false, true]);
```

The next lab adds a third rule. The boolean operator `||` accepts either condition, `&&` requires both and `!` negates a boolean.

For a stateful aggregator, replace `fires(&self, x)` with a method such as `push(&mut self, ts, value)` on a trait called `Aggregate`. The same distinction applies. A generic `A: Aggregate` fixes one concrete type for a call. A `Box<dyn Aggregate>` owns a dynamically chosen implementation, and a vector of those boxes can store different implementations together.

## Choose the dispatch
id: dispatch_match
difficulty: medium
minutes: 3
concepts: traits, generics, dyn

Match each situation to the better choice.

### Match
| Situation | Choice |
|---|---|
| Aggregator type comes from a YAML config at startup | `Box<dyn Aggregate>` |
| Inner loop over 10⁸ points with one known aggregator | `A: Aggregate` generic |
| A `Vec` holding a mix of max, min and mean aggregators | `Vec<Box<dyn Aggregate>>` |

### Explanation
Generics give one specialized, inlinable copy per type. A trait object gives one copy and a runtime choice, which is what a config file or a heterogeneous collection needs.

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

## Keep candidates for a sliding maximum
id: rust_deque
minutes: 6
summary: Update an aggregator with a double-ended queue and account for each discarded reading.
concepts: traits, generics, VecDeque, amortized analysis

The alarm counter borrowed a fixed rule. A streaming aggregator changes on every call. The pattern `&(t, v)` unpacks a borrowed pair. The closure borrows `agg` exclusively to update it as `collect` requests each result.

```rust
trait Aggregate {
    fn push(&mut self, ts: i64, value: i64) -> i64;
}

fn run<A: Aggregate>(agg: &mut A, points: &[(i64, i64)]) -> Vec<i64> {
    points.iter().map(|&(t, v)| agg.push(t, v)).collect()
}

struct Latest(i64);

impl Aggregate for Latest {
    fn push(&mut self, _ts: i64, value: i64) -> i64 {
        self.0 = value;
        self.0
    }
}

let mut latest = Latest(0);
assert_eq!(run(&mut latest, &[(0, 5), (3, 2)]), [5, 2]);
```

`Latest` is a tuple struct with one field, `self.0`. To remember more than one point, `std::collections::VecDeque` gives efficient access at both ends through `front`, `back`, `pop_front`, `pop_back` and `push_back`.

A sliding-window maximum over the last `w` milliseconds needs only the points that could still become the maximum. Keep them in a `VecDeque` with values **strictly decreasing** from front to back:

1. Pop from the front while the front timestamp is out of the window.
2. Pop from the back while the back value is ≤ the new value. Those points are older and not larger, so they can never be the maximum again.
3. Push the new point. The front is the maximum.

Each point is pushed once and popped at most once, so the total cost over `n` points is O(n), even though one push can pop many points.

## Sliding-window maximum
id: window_max
difficulty: hard
minutes: 35
concepts: Rust, traits, VecDeque, amortized analysis

Implement `Aggregate` for `WindowMax`. `push(ts, value)` returns the maximum value among all pushed points with timestamps in `(ts − width, ts]`, including the new one. Timestamps never decrease, but can repeat. `width ≥ 1`.

The grader pushes up to 1 000 000 points with windows holding up to 100 000 of them. Rescanning the window on every push is 10¹¹ steps.

With width 10: pushing `(0, 5)`, `(3, 2)`, `(9, 4)`, `(10, 1)`, `(13, 3)` returns `5, 5, 5, 4, 4`.

### Hints
- Store `(ts, value)` pairs in a `VecDeque`.
- Out of the window means `ts - front.ts >= width`. Timestamps can be anywhere in `i64`, so `ts - width` and `ts - front.ts` can overflow: compute the difference in `i128` (or use `checked_sub` and treat `None` as "far apart"). `saturating_sub` is wrong here: it clamps `ts - width` to `i64::MIN` and evicts a point at `i64::MIN` that is still inside the window.
- Pop from the back while the back value is `<=` the new value. Using `<` keeps equal values and still works, but the deque can grow without bound on constant input.

### Starter
```rust
use std::collections::VecDeque;

trait Aggregate {
    fn push(&mut self, ts: i64, value: i64) -> i64;
}

struct WindowMax {
    width: i64,
    // Add the state you need.
}

impl WindowMax {
    fn new(width: i64) -> Self {
        WindowMax { width }
    }
}

impl Aggregate for WindowMax {
    fn push(&mut self, ts: i64, value: i64) -> i64 {
        value
    }
}
```

### Solution
```rust
use std::collections::VecDeque;

trait Aggregate {
    fn push(&mut self, ts: i64, value: i64) -> i64;
}

struct WindowMax {
    width: i64,
    live: VecDeque<(i64, i64)>,
}

impl WindowMax {
    fn new(width: i64) -> Self {
        WindowMax { width, live: VecDeque::new() }
    }
}

impl Aggregate for WindowMax {
    fn push(&mut self, ts: i64, value: i64) -> i64 {
        while let Some(&(t, _)) = self.live.front() {
            // Widen before subtracting: ts - width overflows i64 near i64::MIN.
            if (ts as i128) - (t as i128) < self.width as i128 {
                break;
            }
            self.live.pop_front();
        }
        while let Some(&(_, v)) = self.live.back() {
            if v > value {
                break;
            }
            self.live.pop_back();
        }
        self.live.push_back((ts, value));
        self.live.front().unwrap().1
    }
}
```

### Files
```python file=problem.py
import random
from collections import deque

from gymkit.spec import Problem


def reference(width, points):
    live, out = deque(), []
    for ts, v in points:
        while live and live[0][0] <= ts - width:
            live.popleft()
        while live and live[-1][1] <= v:
            live.pop()
        live.append((ts, v))
        out.append(live[0][1])
    return out


def big(seed, n=1_000_000, width=100_000):
    rng = random.Random(seed)
    ts, points = 0, []
    for _ in range(n):
        ts += rng.randrange(0, 2)
        points.append([ts, rng.randrange(-10**9, 10**9)])
    return {"width": width, "points": points}


def brute(width, points):
    return [max(v for t, v in points[: i + 1] if t > ts - width) for i, (ts, _) in enumerate(points)]


def cases():
    fixed = [
        (10, []),
        (10, [[0, 5], [3, 2], [9, 4], [10, 1], [13, 3]]),
        (1, [[0, 1], [0, 3], [0, 2], [1, 0], [1, -1]]),
        (5, [[0, 7], [0, 7], [4, 7], [5, 1], [9, 1], [10, 1]]),
        (100, [[i, -i] for i in range(10)]),
        (3, [[i, i % 4] for i in range(20)]),
        (2, [[-10, 4], [-9, -4], [-8, -5], [100, -9223372036854775808]]),
        (10, [[-9223372036854775808, 5], [-9223372036854775807, 1]]),
        (3, [[-9223372036854775808, 2], [0, 1], [9223372036854775807, 0]]),
        (9223372036854775807, [[-9223372036854775808, 9], [9223372036854775806, 1], [9223372036854775807, 0]]),
    ]
    assert reference(10, fixed[-3][1]) == [5, 5]
    out = [{"width": w, "points": p} for w, p in fixed]
    rng = random.Random(1)
    for k in range(10):
        pts, ts = [], rng.randrange(-50, 50)
        for _ in range(60):
            ts += rng.randrange(0, 4)
            pts.append([ts, rng.randrange(-5, 6)])
        out.append({"width": rng.randrange(1, 15), "points": pts, "_name": f"random {k}"})
    assert all(reference(c["width"], c["points"]) == brute(c["width"], c["points"]) for c in out)
    small = big(8, 200_000, 50_000)
    return out + [{**small, "_name": "200k points, wide window"}]


def build():
    return Problem(slug="window_max", title="Sliding-window maximum", difficulty="hard",
                   summary="Rust, traits, VecDeque, amortized analysis", params=["width", "points"],
                   reference=reference, functional_cases=cases, performance_case=big, time_limit_ms={"rust": 120})
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn run<A: Aggregate>(agg: &mut A, points: &[(i64, i64)]) -> Vec<i64> {
    points.iter().map(|&(t, v)| agg.push(t, v)).collect()
}

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let width: i64 = gym_io::arg(args, 0);
        let points: Vec<(i64, i64)> = gym_io::arg(args, 1);
        gym_io::timed(move || run(&mut WindowMax::new(width), &points))
    }));
}
```

### Editorial
The deque holds the "candidates": points that are inside the window and larger than everything after them. Its values decrease from front to back, so the front is the answer. Expiry pops from the front, domination pops from the back, and each point enters and leaves once: O(n) total, O(window) memory in the worst case (strictly decreasing input).

Popping on `<=` rather than `<` means a repeated value replaces the older copy, which keeps the deque small on flat series and still returns the right maximum, because the newer copy expires later.

The expiry test is where the overflow hides. `t > ts - width` is the textbook form, but with `ts = i64::MIN + 1` and `width = 10` the subtraction overflows: a debug build panics and a release build wraps to a huge positive number and evicts everything, returning `[5, 1]` instead of `[5, 5]` for the points `(i64::MIN, 5), (i64::MIN + 1, 1)`. Comparing `ts - t` in `i128` can't overflow, because both values fit in 64 bits.

`while let Some(&(t, _)) = self.live.front()` copies the pair out, so the shared borrow of the deque ends before `pop_front` borrows it mutably.

```rust
use std::collections::VecDeque;

trait Aggregate {
    fn push(&mut self, ts: i64, value: i64) -> i64;
}

struct WindowMax {
    width: i64,
    live: VecDeque<(i64, i64)>,
}

impl WindowMax {
    fn new(width: i64) -> Self {
        WindowMax { width, live: VecDeque::new() }
    }
}

impl Aggregate for WindowMax {
    fn push(&mut self, ts: i64, value: i64) -> i64 {
        while let Some(&(t, _)) = self.live.front() {
            // Widen before subtracting: ts - width overflows i64 near i64::MIN.
            if (ts as i128) - (t as i128) < self.width as i128 {
                break;
            }
            self.live.pop_front();
        }
        while let Some(&(_, v)) = self.live.back() {
            if v > value {
                break;
            }
            self.live.pop_back();
        }
        self.live.push_back((ts, value));
        self.live.front().unwrap().1
    }
}
```

# 6 · Concurrency
Split a batch safely across workers and check when shared state requires synchronization.

## Borrow data across threads
id: scoped_workers
minutes: 11
summary: Split a batch into disjoint slices and reason about when a worker must finish.
concepts: threads, Send, Sync, borrowing

A worker started with `std::thread::spawn` may outlive its caller. Its closure must satisfy `'static`, so it can own a vector but cannot depend on a short borrow of a local array. If the caller needs to reuse the array, define a scope that guarantees the worker finishes in time.

`std::thread::scope` is a function in the standard library's `thread` module. It calls the closure `|scope| { ... }` with a handle for starting workers. A `use std::thread;` import would shorten the path to `thread::scope`.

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

**Track the two borrows.** `split_at_mut(2)` returns two exclusive references to disjoint regions. The worker doubles indices 0 and 1 while the calling thread increments indices 2 and 3. The `move ||` closure takes no arguments and captures `left` by value. What moves is the reference. The array stays with its owner.

The scope joins any outstanding workers before returning. That makes both halves available to the final assertion. Two distinct guarantees matter here. The slices prevent overlapping writes, and the scope keeps their storage alive.

**Read the thread bounds.** `Send` means ownership of a value can safely cross a thread boundary. `Sync` means a shared reference to the value can do so. When workers must update the same counter, `Arc<Mutex<T>>` combines shared ownership with a lock. This example needs neither because the workers have separate regions.

**Scheduling** · Either half may finish first. The final assertion runs after both are done, so the result is deterministic. Thread startup can cost more than this small calculation.

**Check the bounds on the container.**

| Type | Is `Send` when | Is `Sync` when |
|---|---|---|
| `Arc<T>` | `T: Send + Sync` | `T: Send + Sync` |
| `Mutex<T>` | `T: Send` | `T: Send` |
| `RefCell<T>` | `T: Send` | never |
| `Rc<T>` | never | never |

`Arc<T>` needs `T: Sync` to be sent, because every clone hands another thread a shared `&T`. `Mutex<T>` needs only `T: Send`: the lock lets one thread at a time reach the value, so the value just has to be movable between threads. That is why `Arc<Mutex<T>>` works for any `T: Send`.

For example, `Arc<RefCell<i32>>` fails the `Send` bound because `RefCell` tracks its borrows without synchronization. To share a mutable count, protect it with a mutex.

```rust
use std::sync::{Arc, Mutex};
let hits = Arc::new(Mutex::new(0));
let worker_hits = Arc::clone(&hits);
let worker = std::thread::spawn(move || {
    let mut guard = worker_hits.lock().unwrap();
    *guard += 1;
});
worker.join().unwrap();
assert_eq!(*hits.lock().unwrap(), 1);
```

`Arc::clone` shares ownership of the same allocation. The guard releases the lock when it leaves the closure. Here `unwrap` makes the demonstration fail immediately on a poisoned lock or a worker panic. In a service, decide how to handle both failures. Drop a guard before blocking on I/O or a channel send. A bounded `std::sync::mpsc::sync_channel(n)` makes senders wait when the consumer falls behind.

## Divide the work without copying
id: thread_order
difficulty: medium
minutes: 4
concepts: threads, ownership, mutable slices, lifetimes

A caller owns a local vector with an even number of readings. A worker must calibrate the first half in place while the caller calibrates the second half. The caller then needs the complete vector. Which design gives Rust enough information to verify both access and lifetime?

### Choices
- [ ] Use `split_at_mut`, move the left slice into `thread::spawn` and call `join` before the vector goes out of scope.
- [x] Use `split_at_mut`, move the left slice into a scoped worker and use the right slice in the calling thread. Read the vector after the scope.
- [ ] Create `&mut xs[..mid]` and `&mut xs[mid..]` separately, then pass the first to a scoped worker while using the second in the caller.

### Explanation
An ordinary `spawn` requires a `'static` closure even when the caller plans to join immediately. A scope handles the lifetime, but Rust cannot prove that two separate range indexing operations on the vector give disjoint mutable slices. `split_at_mut` supplies that guarantee in one operation.

## Send or Sync
id: send_sync
difficulty: medium
minutes: 3
concepts: Send, Sync

Match each type to what you can do with it across threads.

### Match
| Type | Across threads |
|---|---|
| `Rc<Vec<u8>>` | Neither send nor share |
| `Arc<Vec<u8>>` | Send and share read-only |
| `Arc<Mutex<Vec<u8>>>` | Send, share and mutate under a lock |
| `RefCell<Vec<u8>>` | Send, but not share by reference |

### Explanation
`Rc` uses a non-atomic reference count, so it's neither `Send` nor `Sync`. `RefCell` tracks borrows non-atomically: moving it to one thread is fine, sharing `&RefCell` between two is not.

# 7 · Project · Alert with hysteresis
Detect incidents across batches, then handle noisy signals, gaps and late points.

## Write the state machine first
id: log_design
minutes: 6
summary: Trace a burst of high readings and define exactly when an event occurs.
concepts: state machines, invariants, testing

Use a boolean to detect a transition from inactive to active. A value **above 4** activates the detector, and a value at or below 4 resets it. For the first lab, each input is a complete recording. Start inactive and record only the first index of each consecutive run above the threshold. The next lab splits one recording into batches, so only the beginning of the stream resets the detector.

| Index | Reading | Was active? | Action |
|---|---|---|---|
| 0 | 7 | No | Emit 0 |
| 1 | 8 | Yes | Stay active |
| 2 | 4 | Yes | Reset |
| 3 | 5 | No | Emit 3 |
| 4 | 2 | Yes | Reset |

Before processing an element, `active` describes the previous reading or starts false. First decide whether a transition occurred. Then set `active` to the current reading’s status. This same rule works across empty batches.

**Why the split matters.** Calibration can run on two independent halves. Incident detection depends on the preceding sample. Split `[7, 8, 4, 5, 2]` after the 7 and let both halves start inactive. The second half reports 8 as a new incident, giving the incorrect global indices `[0, 1, 3]`. Carrying one boolean across the split restores `[0, 3]`.

**Connect the loop to the types.** In `for (i, &x) in xs.iter().enumerate()`, each item is a pair containing a `usize` index and a borrowed reading. The pattern copies the integer. The condition `x > 4 && !active` uses the prior state. The first lab returns `i32` indices, so `i as i32` is safe under the 10,000-reading limit. The streaming API keeps `usize` throughout.

## Find every incident start
id: transitions
difficulty: medium
minutes: 15
concepts: Rust, state machines

Return the zero-based index of the first element in each consecutive run of values above 4. Index 0 can start a run. Any value at or below 4 ends it. There are at most 10,000 readings.

`[7, 8, 4, 5, 2]` gives `[0, 3]`. The next lab keeps this detector alive across batches.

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

## Carry state across batches
id: stream_state
minutes: 7
summary: Keep the detector alive while each borrowed batch comes and goes.
concepts: Rust, structs, methods, streaming

Split one input into `[5, 7]`, an empty batch and `[6, 4, 9]`. Resetting the detector at each call incorrectly counts 6 as a new incident. Store the active flag and position in a struct. Each method call borrows only its current input slice.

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

`#[derive(Default)]` generates a `default()` constructor using each field’s default value. For `usize` that is zero, and for `bool` it is `false`. `&mut self` gives the method exclusive access to the cursor. After each call the caller can discard the slice. Add a boolean field to carry the last reading’s alarm status in the same way. An empty batch changes neither field.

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

## Design the alert state machine
id: alert_design
minutes: 8
summary: Pending, firing and resolved states, hysteresis, staleness and late samples.
concepts: state machines, hysteresis, streaming

The simple monitor fires on the first high reading. A noisy signal can make that detector fire and clear repeatedly. The final monitor waits for a streak and uses a lower threshold to clear. Its alert has three states. Samples arrive in batches. The state, including the last accepted timestamp, survives between batches.

| State | Sample | Next state | Event |
|---|---|---|---|
| Ok | value > `fire_above` | Pending(1), or Firing if `for_samples` = 1 | `Firing(ts)` if it fired |
| Pending(n) | value > `fire_above`, no gap | Pending(n + 1), or Firing at `for_samples` | `Firing(ts)` if it fired |
| Pending(n) | value ≤ `fire_above` | Ok | none |
| Firing | value < `clear_below` | Ok | `Resolved(ts)` |
| Firing | otherwise | Firing | none |

Three details make it production-grade:

- **Hysteresis.** `clear_below ≤ fire_above`. Between the two thresholds the alert keeps its state, so a value oscillating around one line doesn't flap.
- **Staleness.** If the gap between this sample and the previous accepted sample is greater than `stale_after`, a Pending streak restarts: the new sample counts as the first of a new streak (if it is above `fire_above`) or returns to Ok. A Firing alert stays firing across gaps.
- **Late samples.** A sample whose timestamp is not greater than the last accepted one is dropped entirely: no state change, and it doesn't update the last timestamp.

With `fire_above = 90`, `clear_below = 70`, `for_samples = 3`, `stale_after = 60` and samples `(0, 95) (30, 97) (60, 99) (90, 80) (120, 60)`, the alert fires at 60 and resolves at 120.

## Trace the gap
id: alert_trace
difficulty: medium
minutes: 4
concepts: state machines, hysteresis

Same configuration: fire above 90, clear below 70, `for_samples` 3, `stale_after` 60. Samples: `(0, 95) (30, 96) (100, 97) (130, 98) (160, 99) (190, 75) (191, 69)`.

At which timestamp does the alert fire?

### Answer
- 160

### Explanation
The gap from 30 to 100 is 70 > 60, so 100 starts a new streak: 100, 130, 160. At 190 the value is 75, between the thresholds, so it keeps firing. It resolves at 191.

## Drive the alert across batches
id: hysteresis
difficulty: hard
minutes: 40
concepts: Rust, state machines, structs, streaming

Implement `Alert::new(fire_above, clear_below, for_samples, stale_after)` and `Alert::ingest(&mut self, batch: &[(i64, i64)]) -> Vec<Event>` with the rules from the design lesson. The grader creates one alert per stream and calls `ingest` once per batch (batches can be empty). Return the events produced by each batch in order.

`for_samples ≥ 1`, `stale_after ≥ 1`, `clear_below ≤ fire_above`. Timestamps and values are `i64`. Compute gaps without overflowing.

### Hints
- An `enum State { Ok, Pending(u32), Firing }` plus `last_ts: Option<i64>` is all the state you need.
- Decide "late" and "gap" from `last_ts` before you change anything.
- `ts - last` can overflow when `last` is very negative. `i64::checked_sub` or `i128` avoids it.

### Starter
```rust
#[derive(Debug, PartialEq)]
enum Event {
    Firing(i64),
    Resolved(i64),
}

struct Alert {
    // Add the state you need.
}

impl Alert {
    fn new(fire_above: i64, clear_below: i64, for_samples: u32, stale_after: i64) -> Self {
        Alert {}
    }

    fn ingest(&mut self, batch: &[(i64, i64)]) -> Vec<Event> {
        Vec::new()
    }
}
```

### Solution
```rust
#[derive(Debug, PartialEq)]
enum Event {
    Firing(i64),
    Resolved(i64),
}

#[derive(Clone, Copy)]
enum State {
    Ok,
    Pending(u32),
    Firing,
}

struct Alert {
    fire_above: i64,
    clear_below: i64,
    for_samples: u32,
    stale_after: i64,
    state: State,
    last_ts: Option<i64>,
}

impl Alert {
    fn new(fire_above: i64, clear_below: i64, for_samples: u32, stale_after: i64) -> Self {
        Alert { fire_above, clear_below, for_samples, stale_after, state: State::Ok, last_ts: None }
    }

    fn ingest(&mut self, batch: &[(i64, i64)]) -> Vec<Event> {
        let mut events = Vec::new();
        for &(ts, value) in batch {
            let stale = match self.last_ts {
                Some(last) if ts <= last => continue,
                Some(last) => (ts as i128) - (last as i128) > self.stale_after as i128,
                None => false,
            };
            self.last_ts = Some(ts);
            let streak = match self.state {
                State::Pending(n) if !stale => n,
                _ => 0,
            };
            self.state = match self.state {
                State::Firing if value < self.clear_below => {
                    events.push(Event::Resolved(ts));
                    State::Ok
                }
                State::Firing => State::Firing,
                _ if value > self.fire_above => {
                    if streak + 1 >= self.for_samples {
                        events.push(Event::Firing(ts));
                        State::Firing
                    } else {
                        State::Pending(streak + 1)
                    }
                }
                _ => State::Ok,
            };
        }
        events
    }
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


def reference(config, batches):
    fire, clear, need, stale_after = config
    state, streak, last, out = "ok", 0, None, []
    for batch in batches:
        events = []
        for ts, v in batch:
            if last is not None and ts <= last:
                continue
            stale = last is not None and ts - last > stale_after
            last = ts
            if state == "firing":
                if v < clear:
                    events.append(["resolved", ts])
                    state = "ok"
                continue
            if state == "pending" and stale:
                state, streak = "ok", 0
            if v > fire:
                streak = streak + 1 if state == "pending" else 1
                if streak >= need:
                    events.append(["firing", ts])
                    state, streak = "firing", 0
                else:
                    state = "pending"
            else:
                state, streak = "ok", 0
        out.append(events)
    return out


def rand(seed, n=400):
    rng = random.Random(seed)
    ts, flat = rng.randrange(-100, 100), []
    for _ in range(n):
        ts += rng.choice([-5, 0, 10, 10, 10, 30, 80])
        flat.append([ts, rng.choice([50, 65, 70, 75, 89, 90, 91, 95, 99])])
    batches, i = [], 0
    while i < len(flat):
        k = rng.randrange(0, 7)
        batches.append(flat[i:i + k])
        i += k
    config = [90, rng.choice([70, 90]), rng.randrange(1, 4), rng.choice([20, 60])]
    return {"config": config, "batches": batches}


def cases():
    cfg = [90, 70, 3, 60]
    fixed = [
        (cfg, []),
        (cfg, [[]]),
        (cfg, [[[0, 95], [30, 97], [60, 99], [90, 80], [120, 60]]]),
        (cfg, [[[0, 95], [30, 96]], [], [[100, 97], [130, 98]], [[160, 99], [190, 75], [191, 69]]]),
        (cfg, [[[0, 95], [30, 96]], [[30, 99], [20, 99], [60, 91]]]),
        (cfg, [[[0, 91], [10, 90], [20, 91], [30, 91], [40, 91]]]),
        ([90, 70, 1, 60], [[[0, 91], [1, 70], [2, 69], [3, 91], [1000, 50]]]),
        ([90, 90, 2, 10], [[[0, 91], [5, 92], [6, 90], [7, 89], [8, 91]]]),
        (cfg, [[[-9223372036854775808, 95], [9223372036854775807, 95]]]),
        ([0, -10, 2, 5], [[[-20, 1], [-15, 2], [-10, -10], [-5, -11]]]),
    ]
    return [{"config": c, "batches": b} for c, b in fixed] + [{**rand(s), "_name": f"random {s}"} for s in range(40)]


def build():
    return Problem(slug="hysteresis", title="Drive the alert across batches", difficulty="hard",
                   summary="Rust, state machines, structs, streaming", params=["config", "batches"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let config: Vec<i64> = gym_io::arg(args, 0);
        let batches: Vec<Vec<(i64, i64)>> = gym_io::arg(args, 1);
        gym_io::timed(move || {
            let mut alert = Alert::new(config[0], config[1], config[2] as u32, config[3]);
            batches.iter().map(|batch| {
                alert.ingest(batch).into_iter().map(|e| match e {
                    Event::Firing(ts) => ("firing".to_string(), ts),
                    Event::Resolved(ts) => ("resolved".to_string(), ts),
                }).collect::<Vec<_>>()
            }).collect::<Vec<_>>()
        })
    }));
}
```

### Editorial
Order the checks the way the spec does: late samples first (skip entirely), then staleness computed from the previous accepted timestamp, then the state transition. Putting the transition in one `match` on the current state, with guards, makes every row of the design table one arm, and the compiler checks that no state is forgotten.

The bugs these tests catch:

- Updating `last_ts` for a late sample, which hides the next real gap.
- Resetting a Firing alert on a gap. Missing data is not recovery.
- Treating `value == fire_above` as above, or `value == clear_below` as below.
- `ts - last` with `last = i64::MIN` overflows: in debug builds that panics, in release it wraps and turns a huge gap into a negative one. Widening to `i128` makes the subtraction exact.
- Keeping the streak on the struct but forgetting to reset it when the alert fires, so after it resolves the next single high sample fires again.

Each sample is O(1) and the alert stores five scalars, however long the stream runs.

```rust
#[derive(Debug, PartialEq)]
enum Event {
    Firing(i64),
    Resolved(i64),
}

#[derive(Clone, Copy)]
enum State {
    Ok,
    Pending(u32),
    Firing,
}

struct Alert {
    fire_above: i64,
    clear_below: i64,
    for_samples: u32,
    stale_after: i64,
    state: State,
    last_ts: Option<i64>,
}

impl Alert {
    fn new(fire_above: i64, clear_below: i64, for_samples: u32, stale_after: i64) -> Self {
        Alert { fire_above, clear_below, for_samples, stale_after, state: State::Ok, last_ts: None }
    }

    fn ingest(&mut self, batch: &[(i64, i64)]) -> Vec<Event> {
        let mut events = Vec::new();
        for &(ts, value) in batch {
            let stale = match self.last_ts {
                Some(last) if ts <= last => continue,
                Some(last) => (ts as i128) - (last as i128) > self.stale_after as i128,
                None => false,
            };
            self.last_ts = Some(ts);
            let streak = match self.state {
                State::Pending(n) if !stale => n,
                _ => 0,
            };
            self.state = match self.state {
                State::Firing if value < self.clear_below => {
                    events.push(Event::Resolved(ts));
                    State::Ok
                }
                State::Firing => State::Firing,
                _ if value > self.fire_above => {
                    if streak + 1 >= self.for_samples {
                        events.push(Event::Firing(ts));
                        State::Firing
                    } else {
                        State::Pending(streak + 1)
                    }
                }
                _ => State::Ok,
            };
        }
        events
    }
}
```
