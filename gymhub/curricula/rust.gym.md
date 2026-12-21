---
id: rust
title: Rust
publish: upload
langs: rust
gpu: false
order: 2.3
---

Rust for engineers who already write C++, Go or Python. You build the core of a metrics agent: compact a time series in place, parse a line protocol without panicking, roll points up into buckets, keep a sliding-window maximum in amortized O(1) per point and drive an alert with hysteresis across batches. The labs are graded on the inputs that crash agents in production: late samples, negative timestamps, integer overflow, duplicate keys and state that must survive between calls.

The board compiles with `rustc --edition=2021` and the standard library only. Code must build on Rust 1.63.

- [The Rust Programming Language](https://doc.rust-lang.org/book/): Chapters 4 (ownership), 9 (errors), 10 (traits and lifetimes), 16 (concurrency).
- [Rust standard library](https://doc.rust-lang.org/std/): `Vec`, `VecDeque`, `HashMap`, `BTreeMap`, `str`.
- [InfluxDB line protocol](https://docs.influxdata.com/influxdb/v2/reference/syntax/line-protocol/): The full format the parsing lab simplifies.
- [Prometheus alerting rules](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/): How `for` delays a firing alert.

# 1 · Ownership and borrowing
Every value has one owner. Borrows are either many readers or one writer, never both.

## Moves, borrows and slices
id: ownership
minutes: 9
summary: Move, copy and borrow; why a push invalidates a reference; editing a vector in place.
concepts: ownership, borrowing, slices, moves

```rust
let mut batch = vec![3, -2, 7];
let first = batch[0];          // i32 is Copy: an independent value
let head = &batch[..2];        // shared borrow of elements 0 and 1
println!("{:?}", head);        // last use of `head`: the borrow ends here
batch.push(9);                 // needs &mut batch: fine, no live borrows
let sent = batch;              // move: `batch` is no longer usable
```

The borrow checker enforces one rule: while a shared borrow is live, nobody mutates; while a mutable borrow is live, nobody else reads. A borrow lives until its last use, not until the end of the block.

The rule exists because of reallocation. `push` may move the whole buffer, so a reference into the old buffer would dangle. C++ calls this iterator invalidation and finds it at runtime, if at all.

Pick the narrowest parameter type:

| You need to | Take |
|---|---|
| read elements | `&[T]` |
| change elements, not the length | `&mut [T]` |
| push, remove, truncate | `&mut Vec<T>` |
| keep the allocation | `Vec<T>` |

A value that may be missing is an `Option<T>`: either `Some(value)` or `None`. `match` makes you handle both:

```rust
let mut newest: Option<i64> = None;      // nothing seen yet
for &ts in &[4, 2, 7] {
    match newest {
        Some(n) if ts <= n => println!("{} is late", ts),   // a guard adds a condition
        _ => newest = Some(ts),                           // None, or a newer timestamp
    }
}
```

This prints `2 is late`. Starting from `None` instead of a made-up value such as `i64::MIN` keeps "no timestamp yet" distinct from a real timestamp. The first lab uses exactly this pattern.

To filter a vector in place, keep a write index `w` and a read index `r`. Copy each kept element from `r` to `w`, then `truncate(w)`. Each element moves at most once and nothing is allocated. `Vec::retain` does the same when the decision depends only on the element itself.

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

## Finish the Rust function
id: rust_syntax
difficulty: easy
minutes: 2
concepts: mutability, expressions

Fill the binding modifier and the final expression. The function sums a batch of signed readings.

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

## Count retransmitted points
id: count_late
difficulty: easy
minutes: 8
concepts: Rust, slices, borrowing

A metrics agent receives `(timestamp, value)` points. A point is a retransmission if its timestamp is not greater than every timestamp before it in the batch. Count the retransmissions. Borrow the batch: the caller keeps it.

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

A disk-usage sensor reads 2 points low. Add 2 to each reading in the batch, then cap it at 100 percent. Change the caller’s slice in place; the grader reads it back after your function returns. Readings range from −1000 to 1000.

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

A metrics agent stores `(timestamp, value)` points. Before upload, compact the series in place:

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

# 2 · Errors and parsing
An agent that panics on one bad line loses every line after it. Parse to `Result` and let the caller decide.

## Result, error enums and ?
id: rust_result
minutes: 9
summary: Option for absence, Result for failure, ?, and lazy iterators.
concepts: Option, Result, enums, error handling, iterators

`Option<T>` is `Some(value)` or `None`: a value that may be absent. `Result<T, E>` is `Ok(value)` or `Err(reason)`: an operation that may fail. Neither lets you use the value without deciding what to do in the other case.

```rust
let first: Option<&i64> = batch.first();             // None for an empty batch
let port: Result<u16, _> = "8080".parse::<u16>();    // Err for "80a"
match first {
    Some(v) => println!("first {}", v),
    None => println!("empty batch"),
}
```

Model the failures your caller acts on, with the data it needs:

```rust
#[derive(Debug, PartialEq)]
enum ConfigError {
    MissingKey(String),
    BadNumber { key: String, raw: String },
}

fn port(map: &HashMap<String, String>) -> Result<u16, ConfigError> {
    let raw = map.get("port").ok_or_else(|| ConfigError::MissingKey("port".into()))?;
    raw.parse::<u16>().map_err(|_| ConfigError::BadNumber { key: "port".into(), raw: raw.clone() })
}
```

`?` returns the error early, converting it with `From` if the function's error type differs. `ok_or_else` turns an `Option` into a `Result`. `map_err` rewrites only the error.

Rules that keep a parser from panicking:

- Never index `s[i..j]` with byte offsets you computed by hand from characters. A slice that splits a UTF-8 character panics. `split`, `split_once`, `find` and `strip_suffix` return valid boundaries.
- `"12".parse::<i32>()` rejects whitespace and `_`. `"+5"` parses. `"9999999999".parse::<i32>()` is an error, not a wrap.
- `"inf".parse::<f64>()` and `"NaN".parse::<f64>()` succeed. If infinities would poison an aggregate, check `is_finite()`.
- `unwrap()` on input data is a crash waiting for its first bad line.

Iterators are lazy. Nothing runs until something consumes them (`sum`, `collect`, `count`, a `for` loop):

```rust
let first_three: Vec<i64> = latencies.iter().copied()
    .filter(|&ms| ms > 250)    // keep slow requests
    .map(|ms| ms - 250)        // excess over the budget
    .take(3)                   // stop after three
    .collect();
```

`take(3)` after `filter` stops after three *slow* requests; before `filter` it would look at only the first three requests. `.iter()` borrows elements, `.iter_mut()` lets you change them, and `.into_iter()` on an owned `Vec` consumes it.

## Where does ? stop?
id: early_exit
difficulty: easy
minutes: 2
concepts: Result, short circuiting

```rust
fn total(lines: &[&str]) -> Result<i32, ParseIntError> {
    let mut sum = 0;
    for line in lines {
        sum += line.parse::<i32>()?;
    }
    Ok(sum)
}
```

`total(&["4", "x", "", "5"])` returns what?

### Choices
- [ ] `Ok(9)`
- [x] the error from parsing `"x"`
- [ ] the error from parsing `""`
- [ ] it panics

### Explanation
`?` returns at the first error. The empty string and `"5"` are never parsed.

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

# 3 · Collections and lifetimes
Aggregate millions of points without cloning a string per point.

## Maps that borrow
id: rust_collections
minutes: 8
summary: HashMap vs BTreeMap, the entry API, borrowed keys and Euclidean division.
concepts: HashMap, BTreeMap, entry API, lifetimes, integer division

`HashMap` is O(1) expected per operation and iterates in an arbitrary order. `BTreeMap` is O(log n) and iterates sorted by key, which is what you want when the output must be ordered.

The entry API does lookup and insert in one step:

```rust
let mut count: HashMap<&str, u64> = HashMap::new();
for name in names {
    *count.entry(name).or_insert(0) += 1;
}
```

Keys can **borrow** from the input. `HashMap<&str, u64>` above stores no strings: each key points into `names`. The compiler checks that `count` doesn't outlive `names`. Clone to `String` only for what you return.

When a function returns a reference, its signature says which input it borrows from:

```rust
fn longest<'a>(a: &'a str, b: &'a str) -> &'a str { if a.len() >= b.len() { a } else { b } }
```

`'a` names a region where both inputs are alive. It never extends a lifetime; it only lets the compiler check the caller.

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

# 4 · Traits and streaming state
Put the algorithm behind a trait, and keep only the state it needs.

## Traits, generics and VecDeque
id: rust_traits
minutes: 9
summary: Define a trait, choose static or dynamic dispatch and keep a monotonic deque.
concepts: traits, generics, dyn, VecDeque, amortized analysis

A trait names behavior. The pipeline depends on the trait, not on a concrete aggregator:

```rust
trait Aggregate {
    fn push(&mut self, ts: i64, value: i64) -> i64;
}

fn run<A: Aggregate>(agg: &mut A, points: &[(i64, i64)]) -> Vec<i64> {
    points.iter().map(|&(t, v)| agg.push(t, v)).collect()
}
```

`A: Aggregate` is static dispatch: the compiler generates a copy of `run` per concrete type and can inline `push`. `&mut dyn Aggregate` is dynamic dispatch through a vtable: one copy of `run`, and the concrete type can be chosen at runtime (from a config file, for example). Use generics in hot loops and `dyn` at configuration boundaries.

A sliding-window maximum over the last `w` milliseconds needs only the points that could still become the maximum. Keep them in a `VecDeque` with values **strictly decreasing** from front to back:

1. Pop from the front while the front timestamp is out of the window.
2. Pop from the back while the back value is ≤ the new value. Those points are older and not larger, so they can never be the maximum again.
3. Push the new point. The front is the maximum.

Each point is pushed once and popped at most once, so the total cost over `n` points is O(n), even though one push can pop many points.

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

# 5 · Concurrency
The compiler rejects data races. It doesn't reject deadlocks or slow locks.

## Threads, Send and Sync
id: scoped_workers
minutes: 9
summary: Scoped threads, Send and Sync, Arc and Mutex, channels.
concepts: threads, Send, Sync, Arc, Mutex, channels

`std::thread::spawn` requires a `'static` closure: the thread may outlive the caller, so it can't borrow the caller's locals. `std::thread::scope` joins every thread before it returns, so scoped threads **can** borrow:

```rust
let mut counts = [0u64; 4];
let shards: Vec<&[u8]> = data.chunks(data.len() / 4 + 1).collect();
std::thread::scope(|s| {
    for (shard, slot) in shards.iter().zip(counts.iter_mut()) {
        s.spawn(move || *slot = shard.iter().filter(|&&b| b == b'\n').count() as u64);
    }
});
let lines: u64 = counts.iter().sum();
```

Each thread gets its own `&mut` slot, so no lock is needed. Prefer this shape: split the data, give each thread exclusive output, combine at the end.

The two marker traits:

- `Send`: a value of the type may move to another thread. `thread::spawn` requires the closure, and so everything it captures, to be `Send`.
- `Sync`: `&T` may be used from several threads at once. Formally, `T: Sync` exactly when `&T: Send`.

The containers state their own bounds, and that is where most compile errors come from:

| Type | Is `Send` when | Is `Sync` when |
|---|---|---|
| `Arc<T>` | `T: Send + Sync` | `T: Send + Sync` |
| `Mutex<T>` | `T: Send` | `T: Send` |
| `RefCell<T>` | `T: Send` | never |
| `Rc<T>` | never | never |

`Arc<T>` needs `T: Sync` to be sent, because every clone hands another thread a shared `&T`. `Mutex<T>` needs only `T: Send`: the lock lets one thread at a time reach the value, so the value just has to be movable between threads. That is why `Arc<Mutex<T>>` works for any `T: Send`.

Here is the bound failing:

```rust
let hits = Arc::new(RefCell::new(0));
let h = Arc::clone(&hits);
std::thread::spawn(move || *h.borrow_mut() += 1);
```

```text
error[E0277]: `RefCell<i32>` cannot be shared between threads safely
  = help: the trait `Sync` is not implemented for `RefCell<i32>`
  = note: required because of the requirements on the impl of `Send` for `Arc<RefCell<i32>>`
```

`RefCell` counts its borrows with a plain integer, so two threads calling `borrow_mut` at once could both succeed. Replace it with `Mutex<i32>` (or `AtomicI64` for a counter) and it compiles.

When threads truly share mutable state, use `Arc<Mutex<T>>` and hold the guard for as short a time as possible:

```rust
let total = { let mut g = state.lock().unwrap(); g.processed += n; g.processed };  // guard dropped here
```

Holding a `MutexGuard` across a slow call (I/O, a channel send that can block) serializes your threads or deadlocks them. For pipelines, `std::sync::mpsc::sync_channel(n)` gives a bounded queue with backpressure: senders block when the consumer falls behind.

## Choose the safe handoff
id: thread_order
difficulty: medium
minutes: 3
concepts: threads, lifetimes

A worker must read half of a large `Vec<u8>` owned by the current function, without copying it, and the function needs the vector afterwards. Which compiles?

### Choices
- [ ] `std::thread::spawn(move || count(&data[..half]))`
- [x] `std::thread::scope(|s| { s.spawn(|| count(&data[..half])); });`
- [ ] `std::thread::spawn(|| count(&data[..half]))`
- [ ] Annotate the slice as `&'static [u8]`.

### Explanation
`spawn` needs a `'static` closure, so it can't borrow `data`; with `move` it would take the vector and the function couldn't use it afterwards. A scope guarantees the thread finishes before `data` can be dropped.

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

# 6 · Project · Alert with hysteresis
A threshold alert that fires on one sample pages someone at 3 a.m. for noise. Production alerts require a streak, clear at a lower level and survive batch boundaries.

## Design the alert state machine
id: alert_design
minutes: 8
summary: Pending, firing and resolved states, hysteresis, staleness and late samples.
concepts: state machines, hysteresis, streaming

The alert has three states. Samples arrive in batches. The state, including the last accepted timestamp, survives between batches.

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

## Find every incident start
id: transitions
difficulty: medium
minutes: 15
concepts: Rust, state machines

Return all zero-based positions where a reading above 4 begins a new incident. The first reading can start one. A value at or below 4 resets the alarm. There are at most 10,000 readings.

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
