---
id: rust
title: Rust
publish: upload
langs: rust
gpu: false
order: 2.3
---

Learn Rust from ownership and borrowing to a crash-safe storage engine, with 72 runnable programs and 45 coding exercises. Everything uses Rust 2021 and the standard library.

**Chapters 1–10** start with expressions, functions and primitive types. Learn how ownership affects strings, slices and collections. Define types, implement traits and test a command-line word counter.

**Chapters 11–22** start with a choice between borrowing and allocating. Write an iterator, a macro and a future. Read binary records, handle errors, coordinate threads and build a line search tool that reads files or standard input.

**Chapters 23–28** build the parts of real systems: an LRU cache, an HTTP router, a memory allocator, a job queue, an async executor and an unsafe vector. The final project is a key-value store that recovers from a crash. The graders reject slow algorithms, lost wakeups, leaks and extra allocations.

- [The Rust Programming Language](https://doc.rust-lang.org/book/): Language concepts and larger examples.
- [Standard library](https://doc.rust-lang.org/std/): Search for a type or method, such as u8, str or split_once.
- [Rust by Example](https://doc.rust-lang.org/rust-by-example/): Edit and run short programs online.
- [Rustlings](https://rustlings.rust-lang.org/): Additional compiler-guided practice.

# 1 · Variables, functions and numbers
Compile a small program, read its types and calculate with signed integers and floating-point numbers.

## Your first Rust program
id: rust_program
minutes: 7
summary: Run a program with Cargo and follow a function call from its arguments to its return value.
concepts: Rust, Cargo, fn, let, macros

Install Rust with [rustup](https://rustup.rs/) if you need a compiler. Run `rustc --version` and `cargo --version` in a terminal to check that both commands are available. Then create your first project.

```sh
cargo new --edition 2021 hello
cd hello
cargo run
```

Cargo creates a package. `Cargo.toml` gives its name, edition and dependencies. For now you only need `src/main.rs`. Replace that file with this program and run `cargo run` again.

```rust
fn area(width: i32, height: i32) -> i32 {
    width * height
}

fn main() {
    let w = 6;
    let h: i32 = 4;
    let result = area(w, h);
    println!("{w} by {h} = {result}");
    assert_eq!(result, 24);
}
```

The program prints `6 by 4 = 24`. Execution begins in `main` even though `area` appears first. Rust reads the function definitions before it checks the calls.

| Syntax | Meaning here |
|---|---|
| `fn area` | Define a function named `area`. |
| `(width: i32, height: i32)` | Two parameters, each a signed 32-bit integer. |
| `-> i32` | The caller gets one signed integer back. |
| `{ width * height }` | A block whose value is the product of its arguments. |
| `let w = 6;` | Create a local binding. The call to `area` tells Rust that `w` must be an `i32`. |
| `let h: i32 = 4;` | Write the type explicitly after the name. |

`area(w, h)` is a function call. The `!` in `println!` and `assert_eq!` marks a macro invocation. The first macro formats and prints its arguments. The second checks that two values compare equal and stops the program on a mismatch. A passing assertion prints nothing. Text after `//` is a comment.

**E0308 · Mismatched types.** Put a semicolon after `width * height` and run `cargo check`. The diagnostic contains `expected i32, found ()`. A semicolon turns that expression into a statement and discards its value. A block with no final expression produces `()`, called unit. Remove the semicolon or write `return width * height;`. Run `cargo fmt` to format the file.

Each lesson has a complete program. To investigate an error code such as E0308, run `rustc --explain E0308`. Start with the first diagnostic, find the highlighted expression and compare its type with the type expected there. Reuse this project or run the program in the [Rust Playground](https://play.rust-lang.org/). The graded exercises supply `main`, so keep the given function signature and edit its body. All examples use Rust 2021 and the standard library.

## Mutation, shadowing and scope
id: bindings
minutes: 6
summary: Use mut to change a binding and a new let to introduce a name, even one of a different type.
concepts: let, mut, const, blocks, shadowing, tuples

```rust
const SECONDS_PER_MINUTE: i32 = 60;

fn split(total: i32) -> (i32, i32) {
    let minutes = total / SECONDS_PER_MINUTE;
    let seconds = total % SECONDS_PER_MINUTE;
    (minutes, seconds)
}

fn main() {
    let mut elapsed = 58;
    elapsed += 5;
    let pair = split(elapsed);
    let (minutes, seconds) = pair;

    let label = {
        let seconds = format!("{seconds:02}");
        format!("{minutes}:{seconds}")
    };
    assert_eq!(label, "1:03");
    assert_eq!(seconds, 3);
    assert_eq!(pair.0, 1);
    println!("{pair:?} -> {label}");
}
```

`let mut elapsed = 58;` creates one mutable integer. `elapsed += 5;` assigns 63 to that same variable. Take out `mut` and Rust reports E0384 on the second assignment. A `const` has an explicit type and a value the compiler can evaluate. It can live outside a function.

`split(63)` returns the tuple `(1, 3)`. The operator `/` divides integers and `%` gives the remainder. A tuple groups a fixed number of values whose types can differ. For example, `(42, true)` can have type `(i32, bool)`. Read a field by position, starting at `.0`, or unpack both fields with a pattern such as `let (minutes, seconds) = pair;`. A one-element tuple needs a comma, as in `(3,)`.

The inner `let seconds` reads the outer integer on its right-hand side. `format!` creates a `String`, and `:02` pads to at least two digits with zeros. Inside the braces the name now refers to `"03"`. This is **shadowing**. The inner name goes out of scope at `}`, so the next assertion sees the integer 3 again.

The last expression in the block supplies `label`. The semicolon **after** the closing brace ends the surrounding `let` statement. `:?` asks for the debug representation of the tuple. The output is `(1, 3) -> 1:03`.

## Integer widths, division and floats
id: numbers
minutes: 10
summary: Choose a numeric type, convert before arithmetic and specify how to handle overflow.
concepts: i32, u8, usize, f64, casts, overflow, division

| Types | What they represent |
|---|---|
| `i8 i16 i32 i64 i128` | Signed integers. An `i8` holds −128 through 127. |
| `u8 u16 u32 u64 u128` | Unsigned integers. A `u8` holds 0 through 255. |
| `usize isize` | Integers the width of a pointer. Lengths and indices use `usize`. |
| `f32 f64` | Binary floating point with about 7 and 15 significant decimal digits respectively. |

Without another constraint, an integer literal defaults to `i32` and a floating literal to `f64`. Write a suffix to choose a type, as in `42u8` or `1_000_i64`. Underscores separate digits for readability. A minus sign negates a value.

```rust
fn main() {
    let a = 250u8;
    let b = 10u8;
    assert_eq!(u16::from(a) + u16::from(b), 260);
    assert_eq!(a.checked_add(b), None);
    assert_eq!(a.saturating_add(b), 255);
    assert_eq!(a.wrapping_add(b), 4);

    let n = -7i32;
    assert_eq!((n / 3, n % 3), (-2, -1));
    assert_eq!((n.div_euclid(3), n.rem_euclid(3)), (-3, 2));

    let mean = f64::from(5) / 2.0;
    assert_eq!(mean, 2.5);
    assert_eq!(f64::from(5 / 2), 2.0);
    assert!((0.1_f64 + 0.2 - 0.3).abs() < 1e-12);
}
```

**Where does the calculation happen?** `u16::from(a)` calls a conversion function on the destination type. The sum is computed in `u16`. Writing `u16::from(a + b)` would add the bytes first. With overflow checks enabled, that addition panics. Use `checked_add` when the caller should handle failure, `saturating_add` to clamp at the type limit, or `wrapping_add` for arithmetic modulo 256. `None` represents the missing result of a checked operation.

An explicit cast can lose information. `300u16 as u8` keeps the low eight bits, producing 44. `u8::try_from(300u16)` reports an error instead.

**Negative time.** Integer division truncates toward zero. For −7 divided by 3, `-7 = -2 * 3 - 1`. Euclidean division chooses a nonnegative remainder, so `-7 = -3 * 3 + 2`. The dot in `n.rem_euclid(3)` calls a method on `n`.

**Fractional time.** For a mean, convert before dividing. Once `5 / 2` has produced 2, the fraction is gone. The last assertion uses a tolerance because most decimal fractions have no exact finite binary representation. Choose a tolerance appropriate to the calculation.

## Convert signed seconds to a time of day
id: clock_parts
summary: Convert signed seconds to hours, minutes and seconds on a 24-hour clock, including times before midnight.
difficulty: easy
minutes: 12
concepts: integers, tuples, rem_euclid

Return `(hour, minute, second)` for a signed number of seconds relative to midnight. Use a 24-hour clock. A day has exactly 86,400 seconds. Accept every `i32` value.

| Seconds | Result |
|---|---|
| `3_661` | `(1, 1, 1)` |
| `-1` | `(23, 59, 59)` |
| `86_401` | `(0, 0, 1)` |

The grader displays tuples as lists. Run the starter once to see how it reports a mismatch.

### Hints
- Reduce the input to the range 0 through 86,399 with one method call.
- Divide by 60 to get whole minutes since midnight. Use the remainder to keep only the minutes in this hour.

### Starter
```rust
fn solve(seconds: i32) -> (i32, i32, i32) {
    (0, 0, 0)
}
```

### Solution
```rust
fn solve(seconds: i32) -> (i32, i32, i32) {
    let day = seconds.rem_euclid(86_400);
    (day / 3600, day / 60 % 60, day % 60)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(seconds):
    hour, rest = divmod(seconds % 86400, 3600)
    return [hour, *divmod(rest, 60)]


def cases():
    return [{'seconds': x} for x in [-2**31, -172801, -86400, -3601, -1, 0, 59, 60, 3661, 86399, 86401, 2**31 - 1]]


def build():
    return Problem(slug="clock_parts", title="Convert signed seconds to a time of day", difficulty="easy",
                   summary="integers, tuples, rem_euclid", params=['seconds'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let seconds: i32 = gym_io::arg(args, 0);
        gym_io::timed(move || solve(seconds))
    }));
}
```

### Editorial
For −1, the remainder is 86,399. That gives 23 whole hours, 1,439 whole minutes and 59 seconds. Only 59 of those minutes belong to the last hour. Reducing first avoids negating `i32::MIN`, whose positive counterpart cannot fit in `i32`.

```rust
fn solve(seconds: i32) -> (i32, i32, i32) {
    let day = seconds.rem_euclid(86_400);
    (day / 3600, day / 60 % 60, day % 60)
}
```

# 2 · Control flow, bytes and arrays
Use boolean expressions and patterns to select a branch, then repeat work with ranges and loops.

## Booleans, if and match
id: rust_branches
minutes: 7
summary: Use boolean conditions for decisions and match to unpack a value or select a range.
concepts: bool, if, match, patterns, return

```rust
fn days(month: u8, year: u32) -> u8 {
    let leap = year % 400 == 0 || (year % 4 == 0 && year % 100 != 0);
    match month {
        2 if leap => 29,
        2 => 28,
        4 | 6 | 9 | 11 => 30,
        1..=12 => 31,
        _ => 0,
    }
}

fn main() {
    assert_eq!(days(2, 1900), 28);
    assert_eq!(days(2, 2000), 29);
    assert_eq!(days(4, 2024), 30);
    let d = days(13, 2024);
    let label = if d == 0 { "invalid" } else { "valid" };
    assert_eq!(label, "invalid");
}
```

A `bool` has two values, `true` and `false`. Comparisons produce booleans. `==` compares, `!=` tests inequality, `!` negates. `a && b` skips `b` if `a` is false. `a || b` skips `b` if `a` is true. For example, `d != 0 && 60 / d > 1` avoids division by zero. Rust requires a boolean condition, so `if d` with an integer fails to compile.

Both `if` and `match` can produce a value. The two branches that initialize `label` must have compatible types. Use `if month == 0 { return 0; }` for an early exit when the remaining code should run only for valid input.

Read each `match` arm as `pattern => expression`. The first matching arm wins. February in 1900 matches the pattern `2`, fails the guard `if leap` and reaches the next arm. The vertical bar separates alternatives in a pattern. The inclusive range catches the remaining valid months. The wildcard `_` handles everything else. Remove it and E0004 lists the uncovered values. The compiler checks all possible `u8` inputs, including zero.

Zero here is an agreed marker for an invalid month. Later we'll give that case its own type with `Option`.

## Bytes, characters and bit operations
id: rust_bytes
minutes: 7
summary: Read numeric literals in different bases and isolate fields using shifts and masks.
concepts: u8, char, bool, binary, hexadecimal, bitwise operators

```rust
fn main() {
    let letter: char = 'A';
    let byte: u8 = b'A';
    assert_eq!(byte, 65);
    assert_eq!(byte, 0x41);
    assert_eq!(byte, 0b0100_0001);
    assert_eq!(char::from(byte), letter);

    let pair = 0b1011_0100u8;
    assert_eq!(pair >> 4, 11);
    assert_eq!(pair & 0x0f, 4);
    assert_eq!((11 << 4) | 4, pair);
    assert_eq!(pair ^ 1, 0b1011_0101);
    assert_eq!(!pair, 0b0100_1011);
}
```

Single quotes denote a `char`, one Unicode scalar value. A `char` occupies four bytes in memory. `b'A'` is an ASCII byte literal. `"A"` is a string slice reference. The value `'é'` is a valid `char`, but `b'é'` is invalid because it isn't ASCII.

One hexadecimal digit represents four bits. `0x41` is `4 * 16 + 1`. Rust also accepts binary with `0b` and octal with `0o`. These prefixes change how you write a number. The suffix in `0xffu8` chooses its type.

In `1011_0100`, shifting right four places leaves `1011`. Bitwise AND with `0000_1111` keeps only the lower four bits. OR combines fields, XOR toggles selected bits and `!` flips every bit of an integer. The high bits of a right shift fill with zeros for unsigned integers. A signed negative integer keeps its sign.

Use a wide enough type **before** shifting. A `u8` cannot hold a result with bits at positions 8 through 15.

## Unpack a hexadecimal color
id: rgb_bytes
summary: Extract the red, green and blue bytes from a packed 32-bit color and discard the alpha channel.
difficulty: easy
minutes: 10
concepts: u32, u8, casts, bit shifts

A `u32` holds four bytes written `0xAARRGGBB` in hexadecimal. Return `(red, green, blue)` as three `u8` values. Ignore the high alpha byte.

`0x8020C0FF` gives `(32, 192, 255)`. `0x00FF0000` gives `(255, 0, 0)`. The board supplies the integer value directly, so no text parsing is involved.

### Hints
- Each pair of hex digits occupies eight bits.
- Move each desired byte to the low end of the integer, then convert it to a byte.

### Starter
```rust
fn solve(color: u32) -> (u8, u8, u8) {
    (0, 0, 0)
}
```

### Solution
```rust
fn solve(color: u32) -> (u8, u8, u8) {
    let red = (color >> 16) as u8;
    let green = (color >> 8) as u8;
    (red, green, color as u8)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(color):
    return list(color.to_bytes(4, 'big')[1:])


def cases():
    return [{'color': x} for x in [0, 255, 0x00ff0000, 0x8000ff00, 0x8020c0ff, 0xff000000, 0x01020304, 0xffffffff]]


def build():
    return Problem(slug="rgb_bytes", title="Unpack a hexadecimal color", difficulty="easy",
                   summary="u32, u8, casts, bit shifts", params=['color'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let color: u32 = gym_io::arg(args, 0);
        gym_io::timed(move || solve(color))
    }));
}
```

### Editorial
The conversion to `u8` deliberately keeps the low eight bits. Shifting `0x8020C0FF` right by 16 gives `0x8020`, and its low byte is `0x20`. A second solution uses `let [_, r, g, b] = color.to_be_bytes();` to unpack a four-byte array.

```rust
fn solve(color: u32) -> (u8, u8, u8) {
    let red = (color >> 16) as u8;
    let green = (color >> 8) as u8;
    (red, green, color as u8)
}
```

## Arrays, ranges and loops
id: rust_loops
minutes: 8
summary: Use for to visit a sequence, while to repeat a condition and break to return a value from loop.
concepts: arrays, indexing, for, while, loop, break, continue

```rust
fn main() {
    let values: [i32; 5] = [4, -3, 0, 6, 9];
    let mut positive = 0;
    for x in values {
        if x == 0 { break; }
        if x < 0 { continue; }
        positive += x;
    }
    assert_eq!(positive, 4);

    let mut squares = [0; 4];
    for i in 0..squares.len() {
        squares[i] = i * i;
    }
    assert_eq!(squares, [0, 1, 4, 9]);

    let mut n = 120;
    while n % 10 == 0 && n > 0 {
        n /= 10;
    }
    let first_digit = loop {
        if n < 10 { break n; }
        n /= 10;
    };
    assert_eq!(first_digit, 1);
}
```

The type `[i32; 5]` fixes one element type and a length. The expression `[0; 4]` builds four zeros. Here `i` is a `usize` because `len()` returns one. Assigning `i * i` lets Rust infer `[usize; 4]` for `squares`. In the first loop `continue` skips the negative number. `break` stops before 6 or 9 is visited.

`0..4` yields 0, 1, 2 and 3. `0..=4` includes 4, which would be outside a four-element array. Indexing outside the array panics. Prefer `for x in values` when you only need the elements.

A `while` checks its condition before the first iteration. A `loop` enters unconditionally. The expression `break n` supplies its result. Here `n` goes from 120 to 12 in the `while` and from 12 to 1 in the `loop`. A plain `break` returns unit.

## Count decimal digits and sum them
id: digit_stats
summary: Count and sum decimal digits with integer arithmetic, including the case where the input is zero.
difficulty: easy
minutes: 10
concepts: loops, u32, tuples

Return `(number_of_digits, sum_of_digits)` for a `u32`. Count zero as one digit. Work with integer arithmetic. The grader checks the returned pair.

`12003` gives `(5, 6)`, `10` gives `(2, 1)` and `0` gives `(1, 0)`.

### Hints
- The remainder modulo ten is the last digit.
- A loop that processes a digit before checking whether to stop handles zero naturally.

### Starter
```rust
fn solve(mut n: u32) -> (u32, u32) {
    (0, 0)
}
```

### Solution
```rust
fn solve(mut n: u32) -> (u32, u32) {
    let (mut count, mut sum) = (0, 0);
    loop {
        count += 1;
        sum += n % 10;
        n /= 10;
        if n == 0 { break (count, sum); }
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(n):
    return [len(str(n)), sum(map(int, str(n)))]


def cases():
    return [{'n': x} for x in [0, 1, 9, 10, 1000, 12003, 101010, 999999999, 4294967295]]


def build():
    return Problem(slug="digit_stats", title="Count decimal digits and sum them", difficulty="easy",
                   summary="loops, u32, tuples", params=['n'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let n: u32 = gym_io::arg(args, 0);
        gym_io::timed(move || solve(n))
    }));
}
```

### Editorial
Each pass removes one digit. For 10 the first pass adds zero and leaves 1. The second adds one and ends the loop. The loop runs once for zero and at most ten times for a `u32`.

```rust
fn solve(mut n: u32) -> (u32, u32) {
    let (mut count, mut sum) = (0, 0);
    loop {
        count += 1;
        sum += n % 10;
        n /= 10;
        if n == 0 { break (count, sum); }
    }
}
```

# 3 · Ownership, slices and Vec
Follow a value through a move, edit part of an array by reference and resize a vector.

## Copying, moving and borrowing
id: ownership
minutes: 9
summary: Pass a String by value to transfer ownership or pass a reference to keep using it.
concepts: ownership, Copy, Clone, String, references, drop

```rust
fn length(text: &String) -> usize {
    text.len()
}

fn finish(mut text: String) -> String {
    text.push('!');
    text
}

fn main() {
    let a = 7;
    let b = a;
    assert_eq!(a + b, 14);

    let name = String::from("Jo");
    let size = length(&name);
    let spare = name.clone();
    let greeting = finish(name);
    assert_eq!((size, greeting.as_str()), (2, "Jo!"));
    assert_eq!(spare, "Jo");
}
```

An integer implements `Copy`. After `let b = a;` either name can still be used. A `String` owns a growable buffer of UTF-8 bytes. Moving a string transfers responsibility for releasing that buffer. Rust releases it when the owner is dropped, usually at the end of the owner's scope.

| Operation | What happens to `name` |
|---|---|
| `length(&name)` | The function borrows the string for reading. The caller can use it again. |
| `name.clone()` | A second string gets its own copy of the text. |
| `finish(name)` | The string moves into `text`. The returned string moves out to `greeting`. |

Try adding `println!("{name}");` after the call to `finish`. E0382 reports a borrow of a moved value. The diagnostic points both to the move and to the later use. If you need to keep using the edited string under the same name, write `let name = finish(name);`.

Here `&String` makes the borrow visible alongside its owned type. A more flexible parameter for reading text is `&str`. It accepts a view into a string as well as a literal. The text chapter shows why.

## Shared references and mutable slices
id: first_reading
minutes: 9
summary: Borrow a contiguous region as &[T] for reading or &mut [T] for editing.
concepts: slices, references, mutable borrows, dereferencing

```rust
fn total(xs: &[i32]) -> i32 {
    let mut sum = 0;
    for &x in xs {
        sum += x;
    }
    sum
}

fn double(xs: &mut [i32]) {
    for x in xs {
        *x *= 2;
    }
}

fn main() {
    let mut numbers = [2, 3, 4, 5];
    let middle = &numbers[1..3];
    assert_eq!(total(middle), 7);
    double(&mut numbers[1..3]);
    assert_eq!(numbers, [2, 6, 8, 5]);
    assert_eq!(total(&numbers), 21);
}
```

A slice reference contains a location and a length. `&numbers[1..3]` borrows elements 1 and 2. No elements are copied when the slice is created. The parameter `&[i32]` accepts slices of any length, including an empty slice.

`&` has three jobs in this program. In a **type**, `&[i32]` describes a shared reference. In an **expression**, `&numbers` borrows the array. In a **pattern**, `for &x in xs` takes each `&i32` yielded by the loop and copies its integer into `x`. You could also use `for x in xs { sum += *x; }`.

The second loop binds `x` to an `&mut i32`. The dereference `*x` names the original element, so the assignment changes the array. `mut numbers` allows a mutable borrow of the array. `&mut [i32]` gives the function exclusive access to that region.

**E0502 · Overlapping borrows.** Move the first assertion below `double`. The shared reference would have to survive an overlapping mutable borrow. Keep its last use before the edit or take a fresh slice after it. For simultaneous edits to disjoint regions, `numbers.split_at_mut(2)` returns two mutable slices.

## Reverse a half-open slice
id: reverse_section
summary: Reverse part of a mutable slice in place while preserving the elements outside the range.
difficulty: easy
minutes: 10
concepts: slices, usize, mutation

Reverse the elements of `xs[start..end]` in place. Leave everything else unchanged. The bounds satisfy `start <= end <= xs.len()`. An empty region does nothing.

For `[1, 2, 3, 4, 5]` with `start = 1` and `end = 4`, the caller should see `[1, 4, 3, 2, 5]`. The grader inspects the original slice after the call.

### Hints
- The slice method reverse changes a slice in place.
- Call the method on just the specified range. Rust borrows the receiver mutably for you.

### Starter
```rust
fn solve(xs: &mut [i32], start: usize, end: usize) {
}
```

### Solution
```rust
fn solve(xs: &mut [i32], start: usize, end: usize) {
    xs[start..end].reverse();
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(xs, start, end):
    return xs[:start] + xs[start:end][::-1] + xs[end:]


def cases():
    return [dict(zip(['xs', 'start', 'end'], row)) for row in [([],0,0), ([1],0,1), ([1,2,3,4,5],1,4), ([4,2,3,1],0,4), ([0,1],2,2), ([2,-3,9],1,3), ([1,2,4],0,2)]]


def build():
    return Problem(slug="reverse_section", title="Reverse a half-open slice", difficulty="easy",
                   summary="slices, usize, mutation", params=['xs', 'start', 'end'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let xs: Vec<i32> = gym_io::arg(args, 0);
        let start: usize = gym_io::arg(args, 1);
        let end: usize = gym_io::arg(args, 2);
        gym_io::timed(move || { let mut xs = xs; solve(&mut xs, start, end); xs })
    }));
}
```

### Editorial
The receiver of `reverse` is the selected slice. The method swaps opposite elements until it reaches the middle. It uses constant extra space. No subtraction from `end` is needed, so `0..0` is safe.

```rust
fn solve(xs: &mut [i32], start: usize, end: usize) {
    xs[start..end].reverse();
}
```

## Borrow two elements for one operation
id: split_borrows
minutes: 11
summary: Split a mutable slice at a known boundary to borrow distinct elements at the same time.
concepts: split_at_mut, disjoint slices, reborrowing, E0499

A print shop moves sheets from one tray to another. The operation needs two mutable references. If both arguments pointed to the same tray, subtracting from one and adding to the other would be a mistake. How can we make the separation visible to Rust?

```rust
fn move_one(source: &mut u32, target: &mut u32) -> bool {
    if *source == 0 || *target == u32::MAX {
        return false;
    }
    *source -= 1;
    *target += 1;
    true
}

fn transfer(trays: &mut [u32], from: usize, to: usize) -> bool {
    if from == to || from >= trays.len() || to >= trays.len() {
        return false;
    }
    let (left, right) = trays.split_at_mut(from.max(to));
    if from < to {
        move_one(&mut left[from], &mut right[0])
    } else {
        move_one(&mut right[0], &mut left[to])
    }
}

fn main() {
    let mut trays = [0, 3, 8];
    assert!(transfer(&mut trays, 2, 0));
    assert_eq!(trays, [1, 3, 7]);
    assert!(transfer(&mut trays, 0, 1));
    assert!(!transfer(&mut trays, 0, 2));
    assert!(!transfer(&mut trays, 1, 1));
    assert_eq!(trays, [0, 4, 7]);
}
```

For `from = 2` and `to = 0`, the split is at 2. The left slice contains `[0, 3]` and the right slice contains `[8]`. The higher index always becomes index zero of the right slice. The lower index keeps its original position on the left. The branch restores the requested direction.

**Read error E0499.** Replace the split and the final `if` expression with `move_one(&mut trays[from], &mut trays[to])`. Run `cargo check`. The first borrow must remain live through the call, and the second expression asks to borrow the same slice mutably again. The check that the indices differ makes sense to us, but indexing twice does not give the compiler two independent regions.

`split_at_mut` returns references to nonoverlapping pieces. When the call ends, the caller can use the entire array again. Check both arithmetic limits before writing either slot. Otherwise a failed addition could leave the source one sheet short.

## Grow, sort and shorten a vector
id: rust_vec
minutes: 8
summary: Choose Vec<T> for variable length and use slice methods for operations that keep the length fixed.
concepts: Vec, push, pop, retain, dedup, sort

```rust
fn main() {
    let mut xs: Vec<i32> = Vec::with_capacity(4);
    assert_eq!(xs.len(), 0);
    xs.push(3);
    xs.extend([1, 3, 1, 2]);
    xs.dedup();
    assert_eq!(xs, [3, 1, 3, 1, 2]);

    xs.sort_unstable();
    xs.dedup();
    assert_eq!(xs, [1, 2, 3]);
    let last = xs.pop();
    assert_eq!(last, Some(3));
    assert_eq!(xs.get(2), None);
    xs.extend_from_slice(&[4, 5]);
    xs.truncate(3);
    assert_eq!(xs, vec![1, 2, 4]);
}
```

`Vec<T>` owns a sequence of elements of one type. `Vec::new()` starts empty. `vec![1, 2]` starts with two values and `vec![0; 8]` starts with eight zeros. Capacity counts available slots before growth needs more space. Length counts initialized elements. Reserving four slots gives no valid indices yet.

`push` adds one element. `extend` accepts a sequence. `pop` removes the last element and returns `Some(value)` or `None` when empty. `xs.get(i)` returns a reference inside `Some` for a valid index and `None` otherwise. Later we'll take these results apart with patterns.

`dedup` removes only consecutive repetitions. The first call changes nothing. Sorting puts equal values together. `sort_unstable` may reorder equal elements, which makes no observable difference for identical integers. Use `sort` when the order of equal records matters.

A function that only reverses or sorts elements can accept `&mut [T]`. One that calls `push` or `truncate` needs access to the vector, for example `&mut Vec<i32>`. Growth may relocate its buffer. Copy an integer you need later before pushing, or borrow it again afterward.

## Merge two vectors into sorted unique values
id: vec_union
summary: Combine two owned vectors into a sorted set of distinct values while reusing the first vector’s storage.
difficulty: easy
minutes: 12
concepts: Vec, ownership, sort_unstable, dedup

Take ownership of two unsorted vectors. Return the distinct integers from either vector in ascending order. Reuse the first vector as your working storage.

`[4, -1, 4]` and `[2, 4, -1]` give `[-1, 2, 4]`. Either input can be empty. The grader checks the values and order.

### Hints
- The first parameter is mutable and the second can be consumed by extend.
- Duplicates may occur far apart. Bring equal values together before calling dedup.

### Starter
```rust
fn solve(mut left: Vec<i32>, right: Vec<i32>) -> Vec<i32> {
    left
}
```

### Solution
```rust
fn solve(mut left: Vec<i32>, right: Vec<i32>) -> Vec<i32> {
    left.extend(right);
    left.sort_unstable();
    left.dedup();
    left
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(left, right):
    return sorted(set(left) | set(right))


def cases():
    return [dict(zip(['left', 'right'], row)) for row in [([],[]), ([3,3,1],[]), ([],[5,2,5]), ([4,-1,4],[2,4,-1]), ([0],[0]), ([2,1,3],[3,4,0]), ([-2**31],[2**31-1,0])] ]


def build():
    return Problem(slug="vec_union", title="Merge two vectors into sorted unique values", difficulty="easy",
                   summary="Vec, ownership, sort_unstable, dedup", params=['left', 'right'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let left: Vec<i32> = gym_io::arg(args, 0);
        let right: Vec<i32> = gym_io::arg(args, 1);
        gym_io::timed(move || solve(left, right))
    }));
}
```

### Editorial
Passing `right` to `extend` consumes it. The first vector grows if necessary. Sorting takes O(n log n) time for n elements and the final scan takes O(n). Returning `left` transfers its buffer to the caller.

```rust
fn solve(mut left: Vec<i32>, right: Vec<i32>) -> Vec<i32> {
    left.extend(right);
    left.sort_unstable();
    left.dedup();
    left
}
```

# 4 · Strings and UTF-8
Build owned text, borrow substrings and distinguish byte offsets from character positions.

## String, &str and UTF-8 boundaries
id: rust_text
minutes: 10
summary: Use byte offsets for slicing and chars or char_indices to walk Unicode scalar values.
concepts: String, str, UTF-8, char, bytes, slices

```rust
fn main() {
    let word: &str = "café";
    assert_eq!(word.len(), 5);
    assert_eq!(word.chars().count(), 4);
    assert_eq!(word.as_bytes(), &[99, 97, 102, 195, 169]);
    assert_eq!(&word[3..5], "é");
    assert_eq!(word.get(..4), None);

    let mut text = String::from(word);
    text.push('!');
    text.push_str(" ☕");
    for (i, ch) in text.char_indices() {
        println!("{i} {ch:?}");
    }
    assert_eq!(text.len(), 10);
}
```

`str` is a sequence of valid UTF-8 bytes. A literal gives you a shared reference, `&str`. `String::from(word)` creates an owned, growable string. `push` appends a `char` while `push_str` appends borrowed text. To pass a `String` to a function taking `&str`, use `&text` or `text.as_str()`.

| Letter | Byte range in `"café"` | Hex bytes |
|---|---|---|
| c | 0..1 | 63 |
| a | 1..2 | 61 |
| f | 2..3 | 66 |
| é | 3..5 | c3 a9 |

Byte 4 is inside `é`. `&word[..4]` would panic and `word.get(..4)` reports the invalid range as `None`. An integer index like `word[3]` produces E0277 because `str` does not implement indexing by a single integer. Choose the unit you need. `as_bytes()[3]` gives 195. `chars().nth(3)` gives `Some('é')`. The latter walks the preceding characters.

The loop prints byte positions 0, 1, 2, 3, 5, 6 and 7. A slice ends **before** its upper bound. Adding `ch.len_utf8()` to a character's starting offset gives the next valid boundary.

One visible symbol can contain multiple scalar values. `"e\u{301}"` combines an e with an accent. It has two `char` values, even though it can look like `"é"`. The exercises use scalar values or bytes explicitly.

## Fit text into a byte limit
id: utf8_prefix
summary: Borrow the longest string prefix that fits a byte budget without splitting a UTF-8 character.
difficulty: medium
minutes: 15
concepts: str, UTF-8, byte offsets, borrowing

Return the longest prefix of `text` occupying at most `limit` UTF-8 bytes. Return a borrowed `&str`. A limit greater than the input length is valid.

For `"café!"`, limits 4, 5 and 20 give `"caf"`, `"café"` and `"café!"`. For `"東京"`, a limit of 2 gives the empty string. Keep each Unicode scalar value intact.

### Hints
- Start at the smaller of the byte limit and the byte length.
- `text.is_char_boundary(end)` is true at zero and at the end of a valid string.

### Starter
```rust
fn solve(text: &str, limit: usize) -> &str {
    ""
}
```

### Solution
```rust
fn solve(text: &str, limit: usize) -> &str {
    let mut end = limit.min(text.len());
    while !text.is_char_boundary(end) {
        end -= 1;
    }
    &text[..end]
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(text, limit):
    return text.encode('utf-8')[:limit].decode('utf-8', errors='ignore')


def cases():
    return [dict(zip(['text', 'limit'], row)) for row in [("", 3), ("abc", 0), ("abc", 2), ("abc", 3), ("abc", 100),
        ("café!", 4), ("café!", 5), ("東京", 2), ("東京", 4), ("a☕b", 3), ("e\u0301", 1),
        ("Жук", 4), ("  a ", 2)]]


def build():
    return Problem(slug="utf8_prefix", title="Fit text into a byte limit", difficulty="medium",
                   summary="str, UTF-8, byte offsets, borrowing", params=['text', 'limit'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let text: String = gym_io::arg(args, 0);
        let limit: usize = gym_io::arg(args, 1);
        gym_io::timed(move || solve(&text, limit).to_owned())
    }));
}
```

### Editorial
A UTF-8 scalar value occupies at most four bytes. The loop backs up at most three positions and stops at a boundary. Zero is always valid. The returned slice points into the original text and requires no allocation.

```rust
fn solve(text: &str, limit: usize) -> &str {
    let mut end = limit.min(text.len());
    while !text.is_char_boundary(end) {
        end -= 1;
    }
    &text[..end]
}
```

## Splitting, trimming and formatting
id: rust_strings
minutes: 7
summary: Choose a splitting rule based on whether repeated delimiters and empty fields matter.
concepts: str, trim, split, lines, format, String

```rust
fn main() {
    let text = "  red   blue\tgreen  ";
    let words: Vec<&str> = text.split_whitespace().collect();
    assert_eq!(words, ["red", "blue", "green"]);
    assert_eq!(words.join(", "), "red, blue, green");

    let fields: Vec<&str> = "a,,b,".split(',').collect();
    assert_eq!(fields, ["a", "", "b", ""]);
    assert_eq!("a=b=c".split_once('='), Some(("a", "b=c")));
    assert_eq!(" x y ".trim(), "x y");

    for (i, line) in "a\r\nb\n".lines().enumerate() {
        println!("{:02} | {}", i + 1, line);
    }
}
```

`split_whitespace` yields nonempty pieces separated by any amount of Unicode whitespace. `split(',')` preserves empty fields, including the one after a trailing comma. `split_once` stops at the first separator, so the second equals sign stays in the value. When the separator is absent it returns `None`.

Each split gives borrowed pieces. `collect` gathers them into the type named on the left. `Vec<&str>` stores views into the original text. `join` creates a new `String` with separators between the pieces. For text that must survive after the input drops, `piece.to_owned()` copies a single piece.

`lines()` removes LF and CRLF terminators. A final newline adds no extra line. `enumerate` pairs each line with an index starting at zero. The two output lines are `01 | a` and `02 | b`. Use `format!` in place of `println!` to keep the formatted text.

## Number nonblank lines
id: line_numbers
summary: Trim and number nonblank lines while preserving their original positions in the input.
difficulty: medium
minutes: 14
concepts: lines, trim, formatting, String

Trim both ends of each input line and omit empty results. Prefix the remaining lines with their **original** line numbers starting at 1, padded to at least two digits, then a space, a vertical bar and a space. Join the results with LF and leave off the final newline. Preserve spaces inside each line.

`"  one  \n\n two   words\r\n"` becomes `"01 | one\n03 | two   words"`. A blank input gives an empty string.

### Hints
- Enumerate the lines before removing blank ones.
- Accumulate formatted strings in a vector. Join the vector with a single newline.

### Starter
```rust
fn solve(text: &str) -> String {
    String::new()
}
```

### Solution
```rust
fn solve(text: &str) -> String {
    let mut out = Vec::new();
    for (i, line) in text.lines().enumerate() {
        let line = line.trim();
        if !line.is_empty() {
            out.push(format!("{:02} | {line}", i + 1));
        }
    }
    out.join("\n")
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(text):
    return '\n'.join(f'{i:02} | {line.strip()}' for i, line in enumerate(text.split('\n'), 1) if line.strip())


def cases():
    return [{'text': x} for x in ["", "\n", " one  \n\n two   words\r\n", "x", "α\r\n\t\r\nβ", " \t ", "a\nb\n", "\n" * 100 + "done"]]


def build():
    return Problem(slug="line_numbers", title="Number nonblank lines", difficulty="medium",
                   summary="lines, trim, formatting, String", params=['text'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let text: String = gym_io::arg(args, 0);
        gym_io::timed(move || solve(&text))
    }));
}
```

### Editorial
If you remove empty lines first, line 3 becomes line 2. Enumerating the original lines preserves their positions. A minimum width of two still allows line 101. Joining inserts a separator only between consecutive results.

```rust
fn solve(text: &str) -> String {
    let mut out = Vec::new();
    for (i, line) in text.lines().enumerate() {
        let line = line.trim();
        if !line.is_empty() {
            out.push(format!("{:02} | {line}", i + 1));
        }
    }
    out.join("\n")
}
```

# 5 · Structs, enums and error handling
Define types with named fields and variants. Make absence and failure explicit in a function signature.

## Fields, constructors and methods
id: rust_structs
minutes: 9
summary: Use an associated function to construct a value and method receivers to control access to its fields.
concepts: struct, impl, Self, self, derive, methods

```rust
#[derive(Debug, PartialEq)]
struct Point {
    x: i32,
    y: i32,
}

impl Point {
    fn new(x: i32, y: i32) -> Self {
        Self { x, y }
    }

    fn is_origin(&self) -> bool {
        self.x == 0 && self.y == 0
    }

    fn translate(&mut self, dx: i32, dy: i32) {
        self.x += dx;
        self.y += dy;
    }

    fn into_pair(self) -> (i32, i32) {
        (self.x, self.y)
    }
}

fn main() {
    let mut p = Point::new(1, -2);
    p.translate(-1, 2);
    assert!(p.is_origin());
    assert_eq!(p, Point { x: 0, y: 0 });
    assert_eq!(p.into_pair(), (0, 0));
}
```

A struct groups named fields. `Self` means `Point` inside this `impl`. In the constructor, `Self { x, y }` abbreviates `Point { x: x, y: y }`. The name `new` is a convention. It is an ordinary associated function called through `Point::new` because there is no receiver.

| Receiver | What the call does |
|---|---|
| `&self` | `p.is_origin()` borrows `p` for reading. |
| `&mut self` | `p.translate(-1, 2)` passes `&mut p` and changes its coordinates. |
| `self` | `p.into_pair()` takes ownership. This `Point` cannot be used afterward. |

The compiler automatically borrows the receiver for the first two calls. `#[derive(Debug, PartialEq)]` generates the formatting and equality implementations used by `assert_eq!`. A struct with two integers only gains implicit copying if you choose to implement `Copy` as well.

## Enum variants and Option
id: rust_option
minutes: 9
summary: Destructure the data carried by an enum variant and handle every possible case.
concepts: enum, Option, match, if let, patterns

```rust
enum Edit {
    Insert(char),
    Delete,
    Replace { from: char, to: char },
}

fn apply(text: &mut String, edit: Edit) -> Option<char> {
    match edit {
        Edit::Insert(ch) => {
            text.push(ch);
            None
        }
        Edit::Delete => text.pop(),
        Edit::Replace { from, to } => {
            if text.ends_with(from) {
                text.pop();
                text.push(to);
                Some(from)
            } else {
                None
            }
        }
    }
}

fn main() {
    let mut s = String::new();
    apply(&mut s, Edit::Insert('a'));
    let old = apply(&mut s, Edit::Replace { from: 'a', to: 'é' });
    if let Some(ch) = old {
        println!("removed {ch}");
    }
    assert_eq!(apply(&mut s, Edit::Delete), Some('é'));
    assert_eq!(apply(&mut s, Edit::Delete), None);
}
```

An `Edit` holds one of three variants. `Delete` carries no data. `Insert` carries a tuple-like field. `Replace` has two named fields. A pattern both tests the variant and introduces local names for its contents. If you add a new variant, this `match` needs a new arm.

`Option<T>` is the standard library enum for an optional value. Its variants `Some(T)` and `None` are in scope automatically. Here the function returns the character removed, if any. Inserting an a succeeds and returns `None` because no character was removed.

Use `if let` when you only care about one pattern. Use `match` if the empty case also needs work. `if let Some(value) = stack.pop()` works the same way for a `Vec`. For a fallback value, `old.unwrap_or('?')` yields the character or a question mark. Calling `unwrap()` on `None` panics.

`String::pop` removes a whole character even if it occupies more than one byte. The second delete sees an empty string, so it returns `None`.

## Implement an undo stack
id: edit_history
summary: Implement undo for text edits with an enum and a stack of previous values.
difficulty: medium
minutes: 20
concepts: struct, enum, Vec, methods, Option

Implement `History::apply`. The attribute `#[derive(Default)]` generates `History::default()` by using each field’s default value. The grader starts with empty text and an empty stack. `Append(s)` adds the whole string as one edit. `Backspace` removes one Unicode scalar value. `Undo` restores the exact text before the most recent edit that changed it, then removes that history entry. Undo itself creates no entry. An empty append, backspace on empty text and undo with no history all do nothing.

After `Append("ab")`, `Append("é")`, `Backspace`, `Undo`, `Undo` the successive texts are `"ab"`, `"abé"`, `"ab"`, `"abé"`, `"ab"`. The grader records the text after each command. You may store a full copy before each change. Inputs have at most 100 commands.

### Hints
- Match the command first. Use a guard to skip edits that would leave the text unchanged.
- push a clone of the old text before a real edit. On Undo, pop returns an Option<String>.

### Starter
```rust
#[derive(Default)]
struct History {
    text: String,
    past: Vec<String>,
}

enum Edit { Append(String), Backspace, Undo }

impl History {
    fn apply(&mut self, edit: Edit) {
    }
}
```

### Solution
```rust
#[derive(Default)]
struct History {
    text: String,
    past: Vec<String>,
}

enum Edit { Append(String), Backspace, Undo }

impl History {
    fn apply(&mut self, edit: Edit) {
        match edit {
            Edit::Append(s) if !s.is_empty() => {
                self.past.push(self.text.clone());
                self.text.push_str(&s);
            }
            Edit::Backspace if !self.text.is_empty() => {
                self.past.push(self.text.clone());
                self.text.pop();
            }
            Edit::Undo => {
                if let Some(old) = self.past.pop() {
                    self.text = old;
                }
            }
            _ => {}
        }
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(commands):
    text, past, out = "", [], []
    for op, s in commands:
        if op == 2:
            if past:
                text = past.pop()
        else:
            new = text + s if op == 0 else text[:-1]
            if new != text:
                past.append(text)
                text = new
        out.append(text)
    return out


def cases():
    return [{'commands': x} for x in [[], [(2,""), (1,"")], [(0,"ab"),(0,"é"),(1,""),(2,""),(2,"")],
        [(0,"abc"),(0,""),(2,""),(2,"")], [(0,"東京"),(1,""),(1,""),(1,""),(2,""),(2,"")],
        [(0,"a"),(0,"b"),(2,""),(0,"c"),(2,""),(2,"")], [(0,"x")]*50 + [(2,"")]*50]]


def build():
    return Problem(slug="edit_history", title="Implement an undo stack", difficulty="medium",
                   summary="struct, enum, Vec, methods, Option", params=['commands'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let commands: Vec<(i32, String)> = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let mut h = History::default();
            commands.into_iter().map(|(op, s)| {
                h.apply(match op { 0 => Edit::Append(s), 1 => Edit::Backspace, _ => Edit::Undo });
                h.text.clone()
            }).collect::<Vec<_>>()
        })
    }));
}
```

### Editorial
`Default` constructs empty strings and vectors here. The last element of `past` is always the text to restore on the next undo. Restoring it moves a string out of the vector. Cloning a snapshot costs time and space proportional to the old text length. Storing inverse edits would use less space for long documents.

```rust
#[derive(Default)]
struct History {
    text: String,
    past: Vec<String>,
}

enum Edit { Append(String), Backspace, Undo }

impl History {
    fn apply(&mut self, edit: Edit) {
        match edit {
            Edit::Append(s) if !s.is_empty() => {
                self.past.push(self.text.clone());
                self.text.push_str(&s);
            }
            Edit::Backspace if !self.text.is_empty() => {
                self.past.push(self.text.clone());
                self.text.pop();
            }
            Edit::Undo => {
                if let Some(old) = self.past.pop() {
                    self.text = old;
                }
            }
            _ => {}
        }
    }
}
```

## Parsing and returning Result
id: rust_result
minutes: 10
summary: Distinguish missing text from malformed numbers and propagate errors with the question mark operator.
concepts: Result, parse, map_err, ok_or, question mark, errors

```rust
#[derive(Debug, PartialEq)]
enum Error {
    MissingEquals,
    BadNumber(String),
}

fn read_count(line: &str) -> Result<u32, Error> {
    let (_, raw) = line.split_once('=').ok_or(Error::MissingEquals)?;
    let number = raw.trim().parse::<u32>()
        .map_err(|_| Error::BadNumber(raw.to_owned()))?;
    Ok(number)
}

fn main() {
    assert_eq!(read_count("n= 12"), Ok(12));
    assert_eq!(read_count("n"), Err(Error::MissingEquals));
    assert_eq!(read_count("n=-1"), Err(Error::BadNumber("-1".into())));
}
```

`Result<T, E>` is an enum. `Ok(value)` contains a `T`. `Err(reason)` contains an `E`. A caller can handle different failures separately.

1. `split_once('=')` returns `Option<(&str, &str)>`. `ok_or` turns `None` into an error and wraps a present pair in `Ok`.
2. `?` extracts that pair on success. On failure it returns from `read_count` immediately. The pattern `(_, raw)` ignores the first field.
3. `parse::<u32>()` selects the target type explicitly. A negative number or a number larger than `u32::MAX` fails to parse.
4. `map_err` applies the closure `|_| Error::BadNumber(raw.to_owned())` only on failure. The bars enclose the parameter. Here `_` discards the parser's error while the body copies the bad field for the caller. The final `?` extracts the integer or returns the new error.

Here is the equivalent `match` for the first line of `read_count`.

```text
let (_, raw) = match line.split_once('=') {
    Some(pair) => pair,
    None => return Err(Error::MissingEquals),
};
```

When error types differ, `?` can convert them using `From` if an implementation exists. Use `map_err` to add context, such as which field failed. In the assertion, `"-1".into()` converts the literal into the `String` expected by the variant.

## Parse an inclusive byte range
id: parse_range
summary: Parse two byte values from a range and distinguish missing delimiters, invalid numbers and reversed bounds.
difficulty: medium
minutes: 17
concepts: Result, Option, split_once, u8, enum

Parse text of the form `start..end` into a pair of `u8` values. First split once on `".."`. Return `Missing` if it is absent. Trim both fields, parse the left and then the right with `parse::<u8>()`, returning `Left` or `Right` at the first failure. Return `Reversed` if both values are valid and the first exceeds the second.

`" 3 .. 9 "` gives `Ok((3, 9))`. `"7..7"` is valid. `"260..x"` gives `Err(Error::Left)`, `"8..1..2"` gives `Err(Error::Right)`. The grader displays the pair as `"3..9"` or the name of the error.

### Hints
- Convert split_once's Option to a Result with ok_or.
- Use two map_err calls to preserve which side failed. Only compare after both parses succeed.

### Starter
```rust
#[derive(Debug)]
enum Error { Missing, Left, Right, Reversed }

fn solve(text: &str) -> Result<(u8, u8), Error> {
    Err(Error::Missing)
}
```

### Solution
```rust
#[derive(Debug)]
enum Error { Missing, Left, Right, Reversed }

fn solve(text: &str) -> Result<(u8, u8), Error> {
    let (a, b) = text.split_once("..").ok_or(Error::Missing)?;
    let a = a.trim().parse::<u8>().map_err(|_| Error::Left)?;
    let b = b.trim().parse::<u8>().map_err(|_| Error::Right)?;
    if a > b { return Err(Error::Reversed); }
    Ok((a, b))
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(text):
    import re
    if '..' not in text:
        return 'Missing'
    a, b = text.split('..', 1)
    values = []
    for s, side in [(a.strip(), "Left"), (b.strip(), "Right")]:
        if not re.fullmatch(r'\+?[0-9]+', s) or int(s) > 255:
            return side
        values.append(int(s))
    a, b = values
    return 'Reversed' if a > b else f'{a}..{b}'


def cases():
    return [{'text': x} for x in ["", "12", " 3 .. 9 ", "7..7", "260..x", "8..1..2", "0..255", "1..256", "-1..2", "9..0",
        "..2", "2..", "12..a", " +1 .. 03 ", "2..9_9", "bad..bad", "٣..4"]]


def build():
    return Problem(slug="parse_range", title="Parse an inclusive byte range", difficulty="medium",
                   summary="Result, Option, split_once, u8, enum", params=['text'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let text: String = gym_io::arg(args, 0);
        gym_io::timed(move || match solve(&text) {
            Ok((a,b)) => format!("{a}..{b}"),
            Err(e) => format!("{e:?}"),
        })
    }));
}
```

### Editorial
A split failure occurs before either parse. Splitting once leaves a second delimiter in the right field, which fails integer parsing. The `u8` parser checks bounds, accepts a leading plus and rejects separators such as underscores in input text.

```rust
#[derive(Debug)]
enum Error { Missing, Left, Right, Reversed }

fn solve(text: &str) -> Result<(u8, u8), Error> {
    let (a, b) = text.split_once("..").ok_or(Error::Missing)?;
    let a = a.trim().parse::<u8>().map_err(|_| Error::Left)?;
    let b = b.trim().parse::<u8>().map_err(|_| Error::Right)?;
    if a > b { return Err(Error::Reversed); }
    Ok((a, b))
}
```

## Separate a missing setting from a bad value
id: optional_parse
minutes: 10
summary: Transpose Option<Result<T, E>> into Result<Option<T>, E> so the question mark can propagate a parsing error.
concepts: Option, Result, transpose, as_deref, parse

A configuration file may omit a timeout. A user who writes `timeout=soon` should see a parse error. Using `.ok()` on the parse result would turn that typo into the same `None` as an absent setting.

```rust
use std::num::ParseIntError;

fn timeout(raw: Option<&str>) -> Result<Option<u16>, ParseIntError> {
    let parsed = raw.map(str::parse::<u16>);
    parsed.transpose()
}

fn main() -> Result<(), ParseIntError> {
    let setting = Some(String::from("0"));
    assert_eq!(timeout(setting.as_deref())?, Some(0));
    assert_eq!(setting.unwrap(), "0");
    assert_eq!(timeout(None)?.unwrap_or(30), 30);
    assert!(timeout(Some("soon")).is_err());
    assert!(timeout(Some("65536")).is_err());
    Ok(())
}
```

`as_deref` borrows an `Option<String>` as an `Option<&str>`. The caller still owns its string. `Option::map` calls the supplied function once for `Some` and skips it for `None`. Here the function is `str::parse::<u16>`. Omitting parentheses passes the function itself.

| Input | After `map` | After `transpose` |
|---|---|---|
| `None` | `None` | `Ok(None)` |
| `Some("0")` | `Some(Ok(0))` | `Ok(Some(0))` |
| `Some("soon")` | `Some(Err(e))` | `Err(e)` |

In `timeout(None)?.unwrap_or(30)`, the `?` handles the outer `Result`. Only the successful path reaches `unwrap_or`. The default therefore applies to absence alone. An explicit zero remains zero.

## Parse an optional retry limit with line numbers
id: retry_setting
summary: Parse a configuration file and distinguish an absent limit from an invalid or repeated setting.
difficulty: medium
minutes: 22
concepts: Option, Result, parsing, enumerate

Read one configuration string. Ignore blank lines and lines whose first non-whitespace character is `#`. Every other line must contain `=` and a nonempty key. Split only at the first `=`. Trim whitespace around key and value. Ignore well-formed entries for keys other than the exact name `retries`.

Return `Ok(None)` when the setting is absent. Otherwise return `Ok(Some(n))` for a single value consisting of ASCII digits in the range 0 to 255. Leading zeros are valid. An empty value, a sign, an inline comment or a repeated `retries` key is an error. Return `Err(line_number)` at the first invalid line, counting from 1 including comments and blank lines.

`"# old\nmode=a=b\nretries = 007"` gives `Ok(Some(7))`. `"retries=0\n\nretries=2"` gives `Err(3)`. The grader prints `missing`, `value 7` or `error 3` for these result shapes.

For the digit check, `value.bytes().all(|b| b.is_ascii_digit())` visits each byte and stops at the first failure. The expression between the parentheses is a small function called a closure. Its parameter `b` sits between vertical bars. Chapter 6 covers closures in detail.

### Hints
- Track the setting as an Option. A value of zero counts as present.
- Use split_once and ok_or to attach a line number to a missing separator. Check digits before parsing because a plus sign can otherwise be accepted.

### Starter
```rust
fn solve(text: &str) -> Result<Option<u8>, usize> {
    todo!()
}
```

### Solution
```rust
fn solve(text: &str) -> Result<Option<u8>, usize> {
    let mut setting = None;
    for (i, line) in text.lines().enumerate() {
        let n = i + 1;
        let line = line.trim();
        if line.is_empty() || line.starts_with('#') { continue; }
        let (key, raw) = line.split_once('=').ok_or(n)?;
        let key = key.trim();
        if key.is_empty() { return Err(n); }
        if key != "retries" { continue; }
        let value = raw.trim();
        if setting.is_some() || !value.bytes().all(|b| b.is_ascii_digit()) {
            return Err(n);
        }
        setting = Some(value.parse::<u8>().map_err(|_| n)?);
    }
    Ok(setting)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(text):
    value = None
    for i, line in enumerate(text.split('\n'), 1):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        key, sep, raw = line.partition('=')
        if not sep or not key.strip():
            return f'error {i}'
        if key.strip() == 'retries':
            raw = raw.strip()
            if value is not None or not raw.isascii() or not raw.isdigit() or int(raw) > 255:
                return f'error {i}'
            value = int(raw)
    return 'missing' if value is None else f'value {value}'


def cases():
    return [{'text': x} for x in ["", "  # skip\nmode=a=b", "retries=0", "# old\nmode=a=b\nretries = 007",
        "retries=0\n\nretries=2", "Retries=99", "retries=+1", "retries=256", "retries=255\r\n",
        "retries=", "retries=٢", "a=b\nbad\nretries=x", "=a", "retries=1 # ok", "retries=2\nbad"]]


def build():
    return Problem(slug="retry_setting", title="Parse an optional retry limit with line numbers", difficulty="medium",
                   summary="Option, Result, parsing, enumerate", params=['text'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let text: String = gym_io::arg(args, 0);
        gym_io::timed(move || match solve(&text) {
            Ok(None) => "missing".to_string(),
            Ok(Some(n)) => format!("value {n}"),
            Err(n) => format!("error {n}"),
        })
    }));
}
```

### Editorial
Number the lines before skipping comments. Validate each line while its original position is available. An empty byte sequence passes `all`, but parsing the empty string still fails. Keeping the parsed number in Some distinguishes zero from absence. Delaying parsing until after the loop could report a later malformed line first.

```rust
fn solve(text: &str) -> Result<Option<u8>, usize> {
    let mut setting = None;
    for (i, line) in text.lines().enumerate() {
        let n = i + 1;
        let line = line.trim();
        if line.is_empty() || line.starts_with('#') { continue; }
        let (key, raw) = line.split_once('=').ok_or(n)?;
        let key = key.trim();
        if key.is_empty() { return Err(n); }
        if key != "retries" { continue; }
        let value = raw.trim();
        if setting.is_some() || !value.bytes().all(|b| b.is_ascii_digit()) {
            return Err(n);
        }
        setting = Some(value.parse::<u8>().map_err(|_| n)?);
    }
    Ok(setting)
}
```

# 6 · Iterators and collections
Transform a sequence, count words and choose a collection by the operations you need.

## Closures and iterator pipelines
id: rust_iterators
minutes: 10
summary: Track the item type through iter, copied, filter and map, then drive the iterator with a consumer.
concepts: Iterator, closures, iter, map, filter, collect, fold

```rust
fn main() {
    let xs = vec![2, -1, 0, 3, 4];
    let min = 0;
    let mut calls = 0;
    let squares = xs.iter().copied()
        .filter(|&x| x >= min)
        .map(|x| {
            calls += 1;
            x * x
        });

    let first: Vec<i32> = squares.take(2).collect();
    assert_eq!(first, [4, 0]);
    assert_eq!(calls, 2);
    assert_eq!(xs.iter().sum::<i32>(), 8);

    let digits = [2, 0, 7];
    let number = digits.into_iter().fold(0, |acc, d| 10 * acc + d);
    assert_eq!(number, 207);
}
```

A closure is a function value written with parameters between vertical bars. It can use local variables from the surrounding scope. The filter reads `min` and the mapping closure mutably borrows `calls`. Rust infers the parameter types from the iterator.

| Expression | What one call receives or produces |
|---|---|
| `xs.iter()` | Produces `&i32` and leaves the vector in place. |
| `.copied()` | Copies an integer from each reference. |
| `.filter(...)` | The predicate borrows each item to test it. The pattern copies the integer from `&i32`. |
| `.map(...)` | The closure takes the surviving integer by value. |
| `.take(2)` | Stops after the first two outputs. |

Constructing `squares` does no multiplication. `collect` asks for an item. The first request produces 4. The second skips −1 and produces 0. Neither 3 nor 4 reaches the closure. Move `take(2)` before `filter` and the output becomes `[4]`.

Use `iter_mut()` for mutable references and `into_iter()` to consume an owned vector. For `Vec<String>` the respective items are `&String`, `&mut String` and `String`. Choose `collect::<Vec<_>>()` to gather results, `sum` for a total or `fold` for an accumulator of your own. The last fold goes through 0 → 2 → 20 → 207.

## Parse a column without losing errors
id: parse_columns
summary: Parse a column of integers and report the original line number of the first invalid value.
difficulty: medium
minutes: 17
concepts: iterators, collect, Result, enumerate

Read a string of lines. Ignore whitespace-only lines. Trim each remaining line and parse it as `i32`. Return the values in order, or `Err(n)` for the first failed parse where n is the original one-based line number. Try using an iterator and `collect`.

`"12\n\n -3\n"` gives `Ok(vec![12, -3])`. `"12\n\n?\n7"` gives `Err(3)`. The grader displays the values or the failing line as a string such as `"line 3"`.

### Hints
- Call enumerate before filtering so blank lines still count toward line numbers.
- An iterator of `Result<T, E>` can collect into `Result<Vec<T>, E>`. Map a parse error to its original line number.

### Starter
```rust
fn solve(text: &str) -> Result<Vec<i32>, usize> {
    Ok(Vec::new())
}
```

### Solution
```rust
fn solve(text: &str) -> Result<Vec<i32>, usize> {
    text.lines()
        .enumerate()
        .filter(|(_, line)| !line.trim().is_empty())
        .map(|(i, line)| line.trim().parse::<i32>().map_err(|_| i + 1))
        .collect()
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(text):
    import re
    out = []
    for i, line in enumerate(text.split('\n'), 1):
        s = line.strip()
        if not s:
            continue
        if not re.fullmatch('[+-]?[0-9]+', s) or not -2**31 <= int(s) < 2**31:
            return f'line {i}'
        out.append(int(s))
    return str(out)


def cases():
    return [{'text': x} for x in ["", "12\n\n -3\n", "12\n\n?\n7", "  \n ", "x\n2\ny", "0\r\n+7\r\n", "1\n2147483648", "1_0", "-2147483648\n2147483647", "5\n5"]]


def build():
    return Problem(slug="parse_columns", title="Parse a column without losing errors", difficulty="medium",
                   summary="iterators, collect, Result, enumerate", params=['text'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let text: String = gym_io::arg(args, 0);
        gym_io::timed(move || match solve(&text) {
            Ok(xs) => format!("{xs:?}"),
            Err(i) => format!("line {i}"),
        })
    }));
}
```

### Editorial
The return type determines what `collect` builds. With `Result<Vec<i32>, usize>` it stops at the first error. With `Vec<Result<i32, usize>>` it would retain every success and failure. Using `filter_map` with `.ok()` would quietly lose invalid rows.

```rust
fn solve(text: &str) -> Result<Vec<i32>, usize> {
    text.lines()
        .enumerate()
        .filter(|(_, line)| !line.trim().is_empty())
        .map(|(i, line)| line.trim().parse::<i32>().map_err(|_| i + 1))
        .collect()
}
```

## Overlapping windows and exact chunks
id: slice_windows
minutes: 11
summary: Choose whether adjacent groups should share elements, and decide what to do with an incomplete final group.
concepts: windows, chunks_exact, remainder, zip, slices

The numbers `[2, 5, 4, 9, 8]` might be readings taken over time or alternating left and right audio samples. The grouping rule changes which values belong together.

```rust
fn main() {
    let xs = [2, 5, 4, 9, 8];
    let changes: Vec<_> = xs.windows(2).map(|w| w[1] - w[0]).collect();
    assert_eq!(changes, [3, -1, 5, -1]);

    let mut pairs = xs.chunks_exact(2);
    let sums: Vec<_> = pairs.by_ref().map(|p| p[0] + p[1]).collect();
    assert_eq!(sums, [7, 13]);
    assert_eq!(pairs.remainder(), &[8]);

    let shifted: Vec<_> = xs.iter().zip(xs.iter().skip(2))
        .map(|(&old, &new)| new - old)
        .collect();
    assert_eq!(shifted, [2, 4, 4]);
}
```

`windows(2)` advances by one item, yielding `[2, 5]`, `[5, 4]`, `[4, 9]` and `[9, 8]`. Each window borrows a slice. The adjacent windows share an element. A mutable iterator with the same overlap would let the caller hold two mutable references to that element.

`chunks_exact(2)` advances by two and leaves the last item for `remainder`. `by_ref` lets the adapter borrow the iterator for the sum calculation so it remains available afterward. Ordinary `chunks(2)` would yield a one-element chunk at the end and indexing it at 1 would panic. All three grouping methods require a nonzero size.

`zip` stops when either input ends. Pairing a sequence with itself shifted by two gives `(2, 4)`, `(5, 9)` and `(4, 8)`. Each difference tells us how much a two-item sum changes when the window moves one place. Starting at 7, the next sums are 9, 13 and 17.

## Find the earliest interval with the largest sum
id: peak_window
summary: Find the highest-sum interval in a single pass, handling negative values and ties.
difficulty: medium
minutes: 23
concepts: zip, slices, rolling sums, widening

Return `Some((start, sum))` for the highest-sum contiguous interval of exactly `width` readings. Use the earliest zero-based index for ties. Return `None` for width zero or larger than the input. A valid interval can have a negative sum.

For `[4, -2, 5, -2, 5]` and width 2, the answer is `Some((1, 3))`. Up to 100,000 readings can each span the full `i32` range. Compute sums in `i64`. Use linear time and constant extra space. The grader represents `None` as an empty list and `Some((i, s))` as `[i, s]`.

### Hints
- Initialize the best result from the first complete interval. Zero is an invalid starting score for all-negative data.
- Pair each outgoing value with the value width places later. Widen each one before subtracting.

### Starter
```rust
fn solve(xs: &[i32], width: usize) -> Option<(usize, i64)> {
    todo!()
}
```

### Solution
```rust
fn solve(xs: &[i32], width: usize) -> Option<(usize, i64)> {
    if width == 0 || width > xs.len() { return None; }
    let mut sum: i64 = xs[..width].iter().copied().map(i64::from).sum();
    let mut best = (0, sum);
    for (i, (&old, &new)) in xs.iter().zip(&xs[width..]).enumerate() {
        sum += i64::from(new) - i64::from(old);
        if sum > best.1 { best = (i + 1, sum); }
    }
    Some(best)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(xs, width):
    if not 0 < width <= len(xs):
        return []
    s = sum(xs[:width])
    best = [0, s]
    for i in range(width, len(xs)):
        s += xs[i] - xs[i-width]
        if s > best[1]:
            best = [i-width+1, s]
    return best


def cases():
    return [dict(zip(['xs', 'width'], row)) for row in [([],0),([],1),([1],0),([1],2),([4,-2,5,-2,5],2),([-9,-8,-7,-6],2),
        ([0,0,0],1),([-2**31,2**31-1],1),([2**31-1]*4,4),([2,-1,2,-1],3),
        (list(range(-500,500)),435)]]


def build():
    return Problem(slug="peak_window", title="Find the earliest interval with the largest sum", difficulty="medium",
                   summary="zip, slices, rolling sums, widening", params=['xs', 'width'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let xs: Vec<i32> = gym_io::arg(args, 0);
        let width: usize = gym_io::arg(args, 1);
        gym_io::timed(move || match solve(&xs, width) {
            Some((i, sum)) => vec![i as i64, sum],
            None => Vec::new(),
        })
    }));
}
```

### Editorial
At iteration i the old window starts at i and the incoming reading ends the window starting at i + 1. Subtract the outgoing reading and add the incoming one. Strict comparison keeps the earlier index on ties. Recomputing each window sum would visit up to width elements per step.

```rust
fn solve(xs: &[i32], width: usize) -> Option<(usize, i64)> {
    if width == 0 || width > xs.len() { return None; }
    let mut sum: i64 = xs[..width].iter().copied().map(i64::from).sum();
    let mut best = (0, sum);
    for (i, (&old, &new)) in xs.iter().zip(&xs[width..]).enumerate() {
        sum += i64::from(new) - i64::from(old);
        if sum > best.1 { best = (i + 1, sum); }
    }
    Some(best)
}
```

## Maps, sets and queues
id: rust_collections
minutes: 10
summary: Use entry for counting, a set for membership and a deque for a queue.
concepts: HashMap, BTreeMap, HashSet, VecDeque, entry, collections

```rust
use std::collections::{HashMap, HashSet, VecDeque};

fn main() {
    let mut counts: HashMap<&str, usize> = HashMap::new();
    let mut seen = HashSet::new();
    let mut queue = VecDeque::new();

    for word in "pear apple pear".split_whitespace() {
        *counts.entry(word).or_insert(0) += 1;
        if seen.insert(word) {
            queue.push_back(word);
        }
    }

    assert_eq!(counts.get("pear"), Some(&2));
    assert_eq!(counts.get("plum"), None);
    assert_eq!(queue.pop_front(), Some("pear"));
    assert_eq!(queue.pop_front(), Some("apple"));
    assert_eq!(queue.pop_front(), None);
}
```

`use` brings names from a module into scope. `std::collections::{HashMap, HashSet}` imports two names with a shared path. Common types including `Vec` and `String` are in the prelude and usually need no import.

**Follow the first pear.** `entry("pear")` identifies the slot for its key. `or_insert(0)` puts zero there if the slot is vacant and returns `&mut usize` either way. The leading `*` writes through that reference. The second pear finds 1 and changes it to 2.

`HashSet::insert` returns true for a new value. The queue therefore sees only the first occurrence of each word. `push_back` and `pop_front` give first-in, first-out order. A `Vec` with `push` and `pop` gives last-in, first-out order. Removing index 0 from a vector shifts the remaining items.

| Requirement | Collection |
|---|---|
| Look up a value by key | `HashMap<K, V>` with keys that implement `Eq` and `Hash` |
| Visit entries in key order | `BTreeMap<K, V>` with keys that implement `Ord` |
| Check membership | `HashSet<T>` or `BTreeSet<T>` for sorted iteration |
| Insert and remove at either end | `VecDeque<T>` |

Hash table iteration order is unspecified. To print reproducible output, sort the entries explicitly or choose an ordered collection.

## Print an ordered word count
id: word_counts
summary: Count words with ASCII case folding and print one row per word in sorted order.
difficulty: medium
minutes: 18
concepts: BTreeMap, entry, split_whitespace, String

Split the input on whitespace. Convert ASCII uppercase letters to lowercase and keep punctuation and non-ASCII characters unchanged. Return one `word count` row per distinct word in Rust string order. Separate rows with LF and omit the final newline.

`"Tea tea coffee Tea!"` gives `"coffee 1\ntea 2\ntea! 1"`. If there are no words, return an empty string.

### Hints
- to_ascii_lowercase returns an owned String suitable for use as a key.
- BTreeMap already iterates in key order. Build a vector of rows and join them.

### Starter
```rust
use std::collections::BTreeMap;

fn solve(text: &str) -> String {
    String::new()
}
```

### Solution
```rust
use std::collections::BTreeMap;

fn solve(text: &str) -> String {
    let mut counts = BTreeMap::new();
    for word in text.split_whitespace() {
        *counts.entry(word.to_ascii_lowercase()).or_insert(0usize) += 1;
    }
    let rows: Vec<_> = counts.into_iter()
        .map(|(word, n)| format!("{word} {n}"))
        .collect();
    rows.join("\n")
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(text):
    from collections import Counter
    import string
    counts = Counter(text.translate(str.maketrans(string.ascii_uppercase, string.ascii_lowercase)).split())
    return '\n'.join(f'{word} {counts[word]}' for word in sorted(counts))


def cases():
    return [{'text': x} for x in ["", "  ", "Tea tea coffee Tea!", "b a b c a b", "A\na\tB", "Ä ä A", "2 10 2", "x "*12, "hi, hi HI hi!"]]


def build():
    return Problem(slug="word_counts", title="Print an ordered word count", difficulty="medium",
                   summary="BTreeMap, entry, split_whitespace, String", params=['text'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let text: String = gym_io::arg(args, 0);
        gym_io::timed(move || solve(&text))
    }));
}
```

### Editorial
Each normalized word becomes an owned key. The entry API increments existing counts without a separate lookup. A tree stores k distinct keys and needs O(log k) comparisons per update. Lexicographic order places `10` before `2`.

```rust
use std::collections::BTreeMap;

fn solve(text: &str) -> String {
    let mut counts = BTreeMap::new();
    for word in text.split_whitespace() {
        *counts.entry(word.to_ascii_lowercase()).or_insert(0usize) += 1;
    }
    let rows: Vec<_> = counts.into_iter()
        .map(|(word, n)| format!("{word} {n}"))
        .collect();
    rows.join("\n")
}
```

# 7 · Generics, traits and lifetimes
Write functions over several types, return borrowed data and implement standard traits.

## Generic parameters and returned references
id: rust_lifetimes
minutes: 10
summary: Use a trait bound for an operation and a lifetime parameter to say which input a result can borrow.
concepts: generics, lifetimes, references, Ord, Option

```rust
fn first<T>(xs: &[T]) -> Option<&T> {
    xs.first()
}

fn smaller<'a, T: Ord>(a: &'a T, b: &'a T) -> &'a T {
    if a <= b { a } else { b }
}

fn main() {
    let nums = [9, 2, 4];
    assert_eq!(first(&nums), Some(&9));
    assert_eq!(*smaller(&nums[0], &nums[1]), 2);

    let a = String::from("apple");
    let saved;
    {
        let b = String::from("pear");
        let answer = smaller(&a, &b);
        saved = answer.to_owned();
    }
    assert_eq!(saved, "apple");
}
```

`<T>` introduces a type parameter. The compiler substitutes the element type of the input slice at a call to `first`. The function borrows the first element. It needs no comparison or copying, so `T` needs no explicit trait bound.

`smaller` needs comparison. `T: Ord` requires a total ordering. Both integers and strings satisfy the bound. Ordinary floating-point types only provide a partial order because of NaN. For several bounds you can put `where T: Ord + Clone` after the return type and before the function body.

The compiler can infer the relationship in `first` because it has one borrowed input. Its full signature is `fn first<'a, T>(xs: &'a [T]) -> Option<&'a T>`. This omission is called lifetime elision.

With two possible sources, `'a` tells the caller that both inputs must stay valid for as long as it uses the returned reference. Replace `answer.to_owned()` with `answer` and E0597 points to the borrow of `b` and the later use of `saved`. Even though apple sorts first, the signature permits either result and `b` is dropped at the inner brace. A lifetime annotation describes a relationship. It cannot keep a local variable alive.

## Borrow a value from a table
id: lookup_borrow
summary: Return a reference to a table value whose lifetime is independent of the search key.
difficulty: medium
minutes: 15
concepts: lifetimes, slices, String, Option

Return a borrowed view of the value in the **first** pair whose key equals `key`. Return `None` when the key is absent. The result must remain usable after the search key is dropped. Read the supplied lifetime annotation before writing the body. Only the table and result share `'a`.

For `[("x", "one"), ("x", "two"), ("empty", "")]`, searching for `"x"` returns `Some("one")` and searching for `"empty"` returns `Some("")`. The grader shows missing values as an empty list and present ones as a list with one string.

### Hints
- The shared lifetime on the table and the output lets you return a view into any value in that table.
- Iterate with for (name, value) in table. value.as_str() borrows the String.

### Starter
```rust
fn solve<'a>(table: &'a [(String, String)], key: &str) -> Option<&'a str> {
    None
}
```

### Solution
```rust
fn solve<'a>(table: &'a [(String, String)], key: &str) -> Option<&'a str> {
    for (name, value) in table {
        if name == key {
            return Some(value.as_str());
        }
    }
    None
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(table, key):
    return next(([v] for k, v in table if k == key), [])


def cases():
    return [dict(zip(['table', 'key'], row)) for row in [([], "x"), ([("x","one"),("x","two")],"x"), ([("empty","")],"empty"),
        ([("x","one")],"y"), ([("","blank"),("a","B")],""), ([("a","A"),("β","two")],"β")]]


def build():
    return Problem(slug="lookup_borrow", title="Borrow a value from a table", difficulty="medium",
                   summary="lifetimes, slices, String, Option", params=['table', 'key'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let table: Vec<(String, String)> = gym_io::arg(args, 0);
        let key: String = gym_io::arg(args, 1);
        gym_io::timed(move || {
            let found = solve(&table, &key);
            drop(key);
            found.into_iter().map(str::to_owned).collect::<Vec<_>>()
        })
    }));
}
```

### Editorial
Only the table owns the matched value. The signature gives `key` an independent, shorter borrow. The grader drops the key before reading the result. Tying both parameters to `'a` would unnecessarily prevent that use. A successful search allocates no string in `solve`.

```rust
fn solve<'a>(table: &'a [(String, String)], key: &str) -> Option<&'a str> {
    for (name, value) in table {
        if name == key {
            return Some(value.as_str());
        }
    }
    None
}
```

## Implement Display for your own type
id: rust_traits
minutes: 10
summary: Define behavior with a trait, implement it for a type and choose how a caller selects the implementation.
concepts: traits, Display, Debug, fmt, impl, dyn

```rust
use std::fmt::{self, Display, Formatter};

#[derive(Debug)]
struct HexByte(u8);

impl Display for HexByte {
    fn fmt(&self, f: &mut Formatter<'_>) -> fmt::Result {
        write!(f, "{:02X}", self.0)
    }
}

fn bracket<T: Display>(value: T) -> String {
    format!("[{value}]")
}

fn main() {
    let byte = HexByte(10);
    assert_eq!(format!("{byte:?}"), "HexByte(10)");
    assert_eq!(bracket(byte), "[0A]");
    assert_eq!(bracket(42), "[42]");
    let items: [&dyn Display; 2] = [&HexByte(15), &42];
    assert_eq!(items[0].to_string(), "0F");
}
```

A trait specifies methods a type must provide. For example, `trait Label { fn label(&self) -> String; }` declares a method without a body. `impl Label for HexByte` would supply it. Standard traits let your values work with existing Rust functions and operators.

`HexByte(u8)` is a tuple struct with one field, accessed as `self.0`. The lowercase `self` in the import brings the module name `fmt` into scope. `Formatter<'_>` uses an inferred lifetime. `write!` writes to the supplied formatter and returns a result that the method passes back. In `:02X`, the zero requests padding, 2 is the minimum width and X selects uppercase hexadecimal.

`Debug` supplies `{:?}` for inspecting values. `Display` supplies `{}` and gives the type a `to_string()` method. You can implement a standard trait here because the wrapper type belongs to your crate.

`bracket` is generic. The compiler knows the concrete type at each call. The array holds different types behind `&dyn Display`. A call through one of these references selects the implementation at runtime. Use `Box<dyn Display>` when the collection should own those values.

## Format a duration with Display
id: format_time
summary: Implement the Display trait to format a duration in hours, minutes and seconds.
difficulty: medium
minutes: 16
concepts: Display, Formatter, tuples, integers

Implement `Display` for `Duration(u32)`. The field counts whole seconds. Output `HH:MM:SS` with at least two digits in each field. Hours may exceed 23. Use the supplied formatter so both `format!` and `to_string` work. The grader checks both.

`Duration(65)` prints `00:01:05` and `Duration(360001)` prints `100:00:01`.

### Hints
- Access the inner seconds as self.0. This time hours accumulate across days.
- write!(f, ...) returns the fmt::Result required by the method.

### Starter
```rust
use std::fmt;

struct Duration(u32);

impl fmt::Display for Duration {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.0)
    }
}
```

### Solution
```rust
use std::fmt;

struct Duration(u32);

impl fmt::Display for Duration {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let n = self.0;
        write!(f, "{:02}:{:02}:{:02}", n / 3600, n / 60 % 60, n % 60)
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(seconds):
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f'{h:02}:{m:02}:{s:02}'


def cases():
    return [{'seconds': x} for x in [0, 1, 59, 65, 3599, 3600, 86399, 86400, 360001, 4294967295]]


def build():
    return Problem(slug="format_time", title="Format a duration with Display", difficulty="medium",
                   summary="Display, Formatter, tuples, integers", params=['seconds'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let seconds: u32 = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let d = Duration(seconds);
            let text = d.to_string();
            assert_eq!(format!("{d}"), text);
            text
        })
    }));
}
```

### Editorial
Reuse the integer decomposition from the clock exercise. A duration keeps all its hours. A field width is a minimum, so `100` prints in full. Writing to `f` sends the characters to the caller's chosen destination.

```rust
use std::fmt;

struct Duration(u32);

impl fmt::Display for Duration {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let n = self.0;
        write!(f, "{:02}:{:02}:{:02}", n / 3600, n / 60 % 60, n % 60)
    }
}
```

## Define a trait and combine different implementations
id: rule_objects
minutes: 12
summary: Use a generic type for one concrete implementation and a trait object when a collection mixes implementations.
concepts: trait, default methods, dyn, Self, dispatch

A file name must be short enough and contain no path separators. These rules have different data. A length limit stores a number. A separator rule needs no fields. Give them one interface so the caller can apply a list of rules.

```rust
trait Rule {
    fn accepts(&self, name: &str) -> bool;

    fn rejects(&self, name: &str) -> bool {
        !self.accepts(name)
    }
}

struct Limit(usize);
struct NoSlash;

impl Rule for Limit {
    fn accepts(&self, name: &str) -> bool {
        name.len() <= self.0
    }
}

impl Rule for NoSlash {
    fn accepts(&self, name: &str) -> bool {
        !name.contains('/')
    }
}

fn first_failure(rules: &[&dyn Rule], name: &str) -> Option<usize> {
    rules.iter().position(|rule| rule.rejects(name))
}

fn main() {
    let short = Limit(4);
    let rules: [&dyn Rule; 2] = [&short, &NoSlash];
    assert_eq!(first_failure(&rules, "lib"), None);
    assert_eq!(first_failure(&rules, "a/b"), Some(1));
    assert_eq!(first_failure(&rules, "café"), Some(0));
    assert_eq!(first_failure(&rules, "src/a"), Some(0));
}
```

`accepts` ends with a semicolon in the trait. Each implementation must provide its body. `rejects` has a default body that calls the current type's `accepts`. Neither implementation needs to repeat the negation.

A parameter `rules: &[T]` with `T: Rule` would work for a slice of several `Limit` values. Every element would need the same type. Here each element is a reference containing a pointer to the value and information about which methods to call. This is dynamic dispatch. The references borrow their targets. A `Vec<Box<dyn Rule>>` could own the rules instead.

`position` tests rules in order and stops at the first rejection. The string `"café"` occupies five bytes. Replace `name.len()` with `name.chars().count()` and the third assertion changes to `None`. Specify the unit in the type name if callers could reasonably expect either.

**Why use `&self`?** Imagine adding `fn duplicate(&self) -> Self;`. A caller with only `&dyn Rule` cannot know the concrete size of the returned value. Restricting that method with `where Self: Sized` keeps it available to concrete types while excluding it from calls through `dyn Rule`.

# 8 · Modules, tests and files
Organize a small crate, test its public functions and handle file paths without splitting strings by hand.

## Crates, modules and unit tests
id: rust_modules
minutes: 9
summary: Control visibility with pub and run unit tests beside the functions they exercise.
concepts: Cargo, crate, mod, use, pub, tests

```rust
mod names {
    fn valid(s: &str) -> bool {
        !s.is_empty() && !s.contains('/')
    }

    pub fn cleaned(raw: &str) -> Option<&str> {
        let s = raw.trim();
        if valid(s) { Some(s) } else { None }
    }

    #[cfg(test)]
    mod tests {
        use super::*;

        #[test]
        fn rejects_empty_and_nested_names() {
            assert!(!valid(""));
            assert_eq!(cleaned("  "), None);
            assert_eq!(cleaned("a/b"), None);
        }
    }
}

use crate::names::cleaned;

fn main() {
    assert_eq!(cleaned(" lib.rs "), Some("lib.rs"));
}
```

A package has a `Cargo.toml` manifest. A crate is a unit the compiler builds. A package can contain a library crate rooted at `src/lib.rs` and a binary crate rooted at `src/main.rs`. Here the entire example is one binary crate.

`mod names { ... }` creates a module. Items are private by default. The parent can call `names::cleaned` because it is public. Calling `names::valid` from `main` produces E0603 because `valid` is private to the module and its descendants. The nested tests can use both functions.

`crate::` begins at the crate root. `super::` begins in the parent module and `self::` in the current module. `use super::*;` brings the accessible names in the parent into the test module.

**Run both paths.** Use `cargo run` to exercise `main` and `cargo test` for the function marked `#[test]`. The test module is compiled only for tests because of `#[cfg(test)]`. Change `!s.is_empty()` to `true` and run `cargo test` again. The assertion for the empty name now identifies the regression.

**Move the module to a file.** Copy everything inside the outer `mod names` braces to `src/names.rs`. Replace the original block in `src/main.rs` with `mod names;`. Keep the import and `main` unchanged. The module path stays the same.

## Move a function into a library and test its public API
id: cargo_library
minutes: 15
summary: An integration test is a separate crate. It reaches your library by package name and can use only its public API.
concepts: Cargo, library, integration tests, doctests, pub use

A label must be nonempty after trimming and must contain no slash. Start with a single file, then separate the library from its caller. The binary, the integration test and the documentation example will call the same implementation.

```rust
mod labels {
    /// Return a trimmed label with no slash.
    pub fn label(raw: &str) -> Option<&str> {
        let s = raw.trim();
        if s.is_empty() || s.contains('/') { None } else { Some(s) }
    }
}

pub use labels::label;

fn main() {
    assert_eq!(label("  notes  "), Some("notes"));
    println!("{}", label("  notes  ").unwrap());
}
```

Create a new package with `cargo new --lib --edition 2021 label_check`. Work inside `label_check`. The downloadable course also includes the finished package in `projects/label_check`.

1. Replace `src/lib.rs` with the code above through `pub use labels::label;`. The module remains private. The public re-export gives callers a short path to the function.
2. Create `src/main.rs` with `use label_check::label;` followed by the entire `fn main` above. Run `cargo run`. The binary prints `notes`. The binary and library are separate crates, so `crate::label` in the binary would refer to the binary's own root.
3. Create `tests/public.rs` with this integration test.

```text
use label_check::label;

#[test]
fn rejects_paths() {
    assert_eq!(label("a/b"), None);
    assert_eq!(label("  "), None);
    assert_eq!(label(" café "), Some("café"));
}
```

Run `cargo test --test public`. Remove `pub` from the re-export and run it again. The compiler reports E0603 because the test imports a private function. Restore `pub`. The implementation module can stay private even though the function is part of the library API.

**Test the documentation.** Add the following lines immediately below the `/// Return` line in `src/lib.rs`. Each `///` attaches documentation to the next item. The three backticks delimit a runnable example.

````text
    ///
    /// ```
    /// use label_check::label;
    /// assert_eq!(label("  title "), Some("title"));
    /// ```
````

Run `cargo test --doc`. Change the expected answer to `Some("  title ")` and watch the example fail. Restore it, then run `cargo test` to run both kinds of tests. A unit test in the module can exercise private helpers. The integration test checks the exported interface and the documentation test checks what you told users to expect.

## Path, PathBuf and std::fs
id: rust_paths
minutes: 8
summary: Use Path for borrowed paths, PathBuf for owned paths and std::fs for file operations that can fail.
concepts: Path, PathBuf, OsStr, fs, io::Result

```rust
use std::fs;
use std::io;
use std::path::{Path, PathBuf};

fn output(input: &Path) -> PathBuf {
    input.with_extension("txt")
}

fn main() -> io::Result<()> {
    let path = Path::new("src").join("main.rs");
    assert_eq!(path.file_stem().unwrap(), "main");
    assert_eq!(path.extension().unwrap(), "rs");
    assert_eq!(output(&path), Path::new("src/main.txt"));

    let manifest = fs::read_to_string("Cargo.toml")?;
    assert!(manifest.contains("[package]"));
    println!("{} bytes", manifest.len());
    Ok(())
}
```

Run this example from the directory of the Cargo project you created. Relative paths start at the process's working directory. `Path::new` borrows a path. `join` builds an owned `PathBuf`. `with_extension` constructs a new path and leaves the original unchanged. Neither method opens a file.

The two `unwrap` calls are justified by the literal file name above. With arbitrary input, `file_stem` and `extension` return `Option<&OsStr>`. For `notes.old.txt` the stem is `notes.old`. The file `.gitignore` has no extension. OS paths may contain non-UTF-8 data. A borrowed `OsStr` has a `to_str()` method that returns `Option<&str>`.

`fs::read_to_string` opens a file, reads it into a `String` and checks for valid UTF-8. `fs::read` gives you a `Vec<u8>` for binary files. `fs::write` creates a file or replaces its existing contents. For large text files, use a buffered reader instead of loading the whole file.

`io::Result<()>` abbreviates `Result<(), std::io::Error>`. Returning it from `main` lets `?` propagate an I/O error to the runtime, which reports it and exits unsuccessfully. `Ok(())` means success with no extra value.

## Extract Rust source names
id: rust_filenames
summary: Use the standard library’s path methods to collect file stems from Rust source paths.
difficulty: medium
minutes: 15
concepts: Path, file_stem, extension, Option

Given UTF-8 file paths, return the base names of those whose final extension is exactly `rs`, without that extension. Ignore directories in the result. Keep the input order and duplicates. Compare case sensitively. Treat the paths as names only, with no filesystem access.

`["src/main.rs", "data.csv", "a/test.unit.rs", ".rs", "LIB.RS"]` gives `["main", "test.unit"]`. Use `std::path::Path`.

### Hints
- `Path::new` borrows each string. Compare `path.extension().and_then(|s| s.to_str())` with `Some("rs")`.
- A stem excludes only the last extension. Convert accepted stems to owned strings before returning.

### Starter
```rust
use std::path::Path;

fn solve(files: &[String]) -> Vec<String> {
    Vec::new()
}
```

### Solution
```rust
use std::path::Path;

fn solve(files: &[String]) -> Vec<String> {
    let mut names = Vec::new();
    for file in files {
        let path = Path::new(file);
        if path.extension().and_then(|s| s.to_str()) == Some("rs") {
            if let Some(stem) = path.file_stem().and_then(|s| s.to_str()) {
                names.push(stem.to_owned());
            }
        }
    }
    names
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(files):
    from pathlib import PurePosixPath
    return [PurePosixPath(f).stem for f in files if PurePosixPath(f).suffix == '.rs']


def cases():
    return [{'files': x} for x in [[], ["src/main.rs", "data.csv", "a/test.unit.rs", ".rs", "LIB.RS"],
        ["a.rs", "b/a.rs", "test.c", "a.rs.txt"], ["src.rs/lib", "", "lib.rs", "π.rs", "a."],
        ["lib.rs.rs", ".hidden.rs", "dir.with.dots/a.rs"]]]


def build():
    return Problem(slug="rust_filenames", title="Extract Rust source names", difficulty="medium",
                   summary="Path, file_stem, extension, Option", params=['files'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let files: Vec<String> = gym_io::arg(args, 0);
        gym_io::timed(move || solve(&files))
    }));
}
```

### Editorial
`Option::and_then` only runs the conversion on a present path component. If either step fails, the result is `None`. A plain suffix check would incorrectly accept the name `.rs`. Only the output stems are copied.

```rust
use std::path::Path;

fn solve(files: &[String]) -> Vec<String> {
    let mut names = Vec::new();
    for file in files {
        let path = Path::new(file);
        if path.extension().and_then(|s| s.to_str()) == Some("rs") {
            if let Some(stem) = path.file_stem().and_then(|s| s.to_str()) {
                names.push(stem.to_owned());
            }
        }
    }
    names
}
```

# 9 · Smart pointers and threads
Compare shared ownership with borrowing. Use scoped workers to read slices and channels to transfer owned values.

## Box, Rc and RefCell
id: rust_pointers
minutes: 10
summary: Decide who owns a value, then decide how access to that value is checked.
concepts: Box, Rc, RefCell, ownership, interior mutability

```rust
use std::cell::RefCell;
use std::rc::Rc;

fn main() {
    let boxed = Box::new(42);
    assert_eq!(*boxed, 42);

    let a = Rc::new(RefCell::new(vec![1, 2]));
    let b = Rc::clone(&a);
    assert_eq!(Rc::strong_count(&a), 2);

    {
        let mut values = b.borrow_mut();
        values.push(3);
        assert!(a.try_borrow().is_err());
    }

    assert_eq!(a.borrow().len(), 3);
    drop(b);
    assert_eq!(Rc::strong_count(&a), 1);
}
```

A `Box<T>` owns a heap allocation. Moving the box transfers ownership. The pointer has a known size even when the structure it points to is recursive. For instance, `enum List { End, Node(i32, Box<List>) }` can have a finite size because the next node lives behind a pointer.

`Rc<T>` provides shared ownership on one thread. `Rc::clone(&a)` creates another handle to the same allocation. The two handles see the same vector. The value is dropped when the last strong handle goes away. For links that should allow the target to be dropped, use `Rc::downgrade` to make a `Weak` handle.

`RefCell<T>` checks the usual many-readers-or-one-writer rule at runtime. `borrow_mut()` returns a guard. The write borrow lasts until that guard is dropped at the inner closing brace. A call to `borrow()` inside the block would panic. `try_borrow()` reports a conflict through a `Result` instead. After the block, the reader sees the new length.

If one owner can pass `&mut T` directly, the compiler can check the borrow without those runtime guards.

## Let a child refer back to its parent
id: weak_links
minutes: 11
summary: Use a weak link for a relationship that should stop working when the last owner disappears.
concepts: Rc, Weak, RefCell, downgrade, upgrade

A folder owns the entries inside it. The editor can also keep an entry open after the folder closes. Following an entry back to its folder must then handle a missing parent.

```rust
use std::cell::RefCell;
use std::rc::{Rc, Weak};

struct Folder {
    name: String,
    entries: RefCell<Vec<Rc<Entry>>>,
}

struct Entry {
    parent: Weak<Folder>,
}

fn main() {
    let folder = Rc::new(Folder {
        name: "notes".into(),
        entries: RefCell::new(Vec::new()),
    });
    let entry = Rc::new(Entry { parent: Rc::downgrade(&folder) });
    folder.entries.borrow_mut().push(Rc::clone(&entry));
    assert_eq!(Rc::strong_count(&entry), 2);
    assert_eq!(Rc::strong_count(&folder), 1);

    let held = entry.parent.upgrade().unwrap();
    assert_eq!(held.name, "notes");
    drop(folder);
    assert!(entry.parent.upgrade().is_some());
    drop(held);
    assert!(entry.parent.upgrade().is_none());
    assert_eq!(Rc::strong_count(&entry), 1);
}
```

`Rc::clone` creates a second owner of the entry. `Rc::downgrade` creates a link to the folder without adding an owner. Those two operations determine whether the structure can be freed.

| After this statement | Strong folder handles | Strong entry handles |
|---|---|---|
| Push the entry | 1 | 2 |
| Bind `held` | 2 | 2 |
| Drop `folder` | 1 | 2 |
| Drop `held` | 0 | 1 |

`upgrade` returns `Option<Rc<Folder>>`. On success the new handle keeps the folder alive until that handle is dropped. The temporary handle inside `is_some` lasts through that assertion. After `drop(held)` the folder value and its vector are destroyed, releasing the vector's handle to the entry.

A strong link in each direction would leave both counts above zero even after the editor dropped its handles. `RefCell` controls access to the vector. It cannot break an ownership cycle.

## Scoped threads, locks and channels
id: scoped_workers
minutes: 12
summary: Borrow local data within a thread scope or move an owned value to a worker and receive a result.
concepts: threads, Send, Sync, Arc, Mutex, channels

```rust
use std::sync::{mpsc, Arc, Mutex};
use std::thread;

fn main() {
    let mut xs = [1, 2, 3, 4];
    thread::scope(|scope| {
        let (left, right) = xs.split_at_mut(2);
        scope.spawn(move || {
            for x in left { *x *= 2; }
        });
        for x in right { *x += 1; }
    });
    assert_eq!(xs, [2, 4, 4, 5]);

    let (tx, rx) = mpsc::channel();
    let worker = thread::spawn(move || {
        tx.send(String::from("done")).unwrap();
    });
    assert_eq!(rx.recv().unwrap(), "done");
    worker.join().unwrap();

    let shared = Arc::new(Mutex::new(0));
    let other = Arc::clone(&shared);
    thread::spawn(move || {
        let mut guard = other.lock().unwrap();
        *guard += 1;
    }).join().unwrap();
    assert_eq!(*shared.lock().unwrap(), 1);
}
```

**Borrow the data.** `split_at_mut` gives two disjoint mutable slices. The closure `move ||` takes no arguments and captures the left reference by value. The array stays with the caller. The scope waits for outstanding workers. Both halves are available after it returns.

**Transfer a value.** An ordinary `thread::spawn` can outlive its caller. Its closure must satisfy `'static`, so moving a short-lived reference into the closure is insufficient. Here the closure owns the sender. Sending a `String` transfers ownership through the channel. `recv` blocks until a message arrives or every sender is dropped. `join` waits for the worker and reports a panic as an error.

**Share one value.** `Arc` counts owners atomically. `Mutex::lock` grants one holder access to the protected integer. Dropping the guard releases the lock. Keep that scope short, particularly before waiting for another thread. The example uses `unwrap` to surface unexpected thread, channel or lock failures.

`Send` means ownership can move between threads. `Sync` means a shared reference can cross threads. `Rc` has neither property. `RefCell<i32>` is `Send` but lacks `Sync`. `Arc<RefCell<i32>>` still cannot be shared safely. `Arc<Mutex<i32>>` can.

## Score two halves in parallel
id: parallel_totals
summary: Split a borrowed slice between a scoped worker and the calling thread and total a shared scoring function.
difficulty: medium
minutes: 22
concepts: thread::scope, split_at, Sync, closures, join

Split the input at `xs.len() / 2`. Call `score` once for each element, with the left half on a scoped worker and the right half on the calling thread. Return `(left_total, right_total)`. `T` has no `Clone` bound, so both threads must borrow the slice.

If `score` returns the number itself, `[1, 2, 3, 4, 5]` gives `(3, 12)`. An empty half totals 0.

The two halves must run at the same time. In the grader the first call on each side waits for the other side to start. A version that finishes one half before it starts the other fails.

### Hints
- split_at returns two shared slices. Both closures can borrow score because its type is Sync.
- Save the handle returned by scope.spawn. Compute the other total before joining.

### Starter
```rust
fn solve<T: Sync>(xs: &[T], score: impl Fn(&T) -> i64 + Sync) -> (i64, i64) {
    (0, 0)
}
```

### Solution
```rust
fn solve<T: Sync>(xs: &[T], score: impl Fn(&T) -> i64 + Sync) -> (i64, i64) {
    let total = |part: &[T]| part.iter().map(&score).sum::<i64>();
    let (left, right) = xs.split_at(xs.len() / 2);
    std::thread::scope(|s| {
        let task = s.spawn(|| total(left));
        let b = total(right);
        (task.join().unwrap(), b)
    })
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(xs):
    mid = len(xs) // 2
    return [str(sum(xs[:mid])), str(sum(xs[mid:])), "overlapped" if mid else "one side is empty"]


def cases():
    return [{'xs': x} for x in [[], [7], [-1, 2], [1, 2, 3, 4, 5], [-2**31, -2**31, 2**31 - 1, 2**31 - 1],
                                [2**31 - 1] * 6, list(range(-23, 100)), [1] * 2001]]


def build():
    return Problem(slug="parallel_totals", title="Score two halves in parallel", difficulty="medium",
                   summary="thread::scope, split_at, Sync, closures, join", params=['xs'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

/// Run `work` on its own thread and fail the case if it takes longer than `seconds`.
/// After one case ran out of time the others get 2 seconds, so the learner sees every result.
fn guarded<T: Send + 'static>(seconds: u64, late: &str, work: impl FnOnce() -> T + Send + 'static) -> T {
    static LATE: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
    let seconds = if LATE.load(std::sync::atomic::Ordering::SeqCst) { 2 } else { seconds };
    let (tx, rx) = std::sync::mpsc::channel();
    std::thread::spawn(move || {
        let _ = tx.send(std::panic::catch_unwind(std::panic::AssertUnwindSafe(work)));
    });
    match rx.recv_timeout(std::time::Duration::from_secs(seconds)) {
        Ok(Ok(value)) => value,
        Ok(Err(cause)) => match (cause.downcast_ref::<String>(), cause.downcast_ref::<&str>()) {
            (Some(text), _) => panic!("{text}"),
            (_, Some(text)) => panic!("{text}"),
            _ => panic!("the solution panicked"),
        },
        Err(_) => {
            LATE.store(true, std::sync::atomic::Ordering::SeqCst);
            panic!("{late}")
        }
    }
}

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let xs: Vec<i32> = gym_io::arg(args, 0);
        gym_io::timed(move || guarded(10, "solve did not return", move || {
            use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering::SeqCst};
            use std::time::{Duration, Instant};
            struct Reading(usize, i32);
            let mid = xs.len() / 2;
            let items: Vec<Reading> = xs.into_iter().enumerate().map(|(i, x)| Reading(i, x)).collect();
            let started = [AtomicBool::new(false), AtomicBool::new(false)];
            let (alone, calls) = (AtomicBool::new(false), AtomicUsize::new(0));
            let (left, right) = solve(&items, |item: &Reading| {
                calls.fetch_add(1, SeqCst);
                let side = usize::from(item.0 >= mid);
                if mid > 0 && !started[side].swap(true, SeqCst) {
                    let start = Instant::now();
                    while !started[1 - side].load(SeqCst) && start.elapsed() < Duration::from_secs(2) {
                        std::thread::sleep(Duration::from_millis(1));
                    }
                    if !started[1 - side].load(SeqCst) { alone.store(true, SeqCst); }
                }
                i64::from(item.1)
            });
            let verdict = if calls.load(SeqCst) != items.len() { "score was not called once per element" }
                else if mid == 0 { "one side is empty" }
                else if alone.load(SeqCst) { "one half waited for the other" }
                else { "overlapped" };
            vec![left.to_string(), right.to_string(), verdict.to_string()]
        }))
    }));
}
```

### Editorial
Both slices are shared borrows, so the threads can read them without a lock. `T: Sync` allows `&T` to cross to the worker, and the bound on `score` does the same for the closure. The scope guarantees that the worker ends before those borrows do.

Joining before computing `total(right)` would give the same numbers and take twice as long. The order of the returned pair depends on the slice boundary and never on which thread finishes first.

For a few additions, starting a thread costs more than the work. This shape pays off when `score` is expensive or the slice is large.

```rust
fn solve<T: Sync>(xs: &[T], score: impl Fn(&T) -> i64 + Sync) -> (i64, i64) {
    let total = |part: &[T]| part.iter().map(&score).sum::<i64>();
    let (left, right) = xs.split_at(xs.len() / 2);
    std::thread::scope(|s| {
        let task = s.spawn(|| total(left));
        let b = total(right);
        (task.join().unwrap(), b)
    })
}
```

# 10 · Buffered I/O and a command-line program
Write a reusable text counter, test it with in-memory input and connect it to a file or standard input.

## Read a line without losing its terminator
id: rust_reader
minutes: 9
summary: Reuse a String with read_line and distinguish an empty line from the end of input.
concepts: std::io, BufRead, Read, Write, EOF, String

```rust
use std::io::{self, BufRead, Write};

fn copy_numbered<R: BufRead, W: Write>(mut input: R, mut output: W) -> io::Result<()> {
    let mut line = String::new();
    let mut n = 0;
    loop {
        line.clear();
        let bytes = input.read_line(&mut line)?;
        if bytes == 0 { break; }
        n += 1;
        write!(output, "{n} {line}")?;
    }
    Ok(())
}

fn main() -> io::Result<()> {
    let mut output = Vec::new();
    copy_numbered(&b"a\n\nb"[..], &mut output)?;
    assert_eq!(output, b"1 a\n2 \n3 b");
    Ok(())
}
```

`Read` supplies bytes. `BufRead` adds operations such as `read_line` for buffered input. `Write` accepts bytes. Each is a trait, so the same function works with files, the terminal or an in-memory buffer.

The program passes a borrowed byte slice as input. The expression `b"a\n\nb"` is a byte string literal, and `[..]` selects its full range. `Vec<u8>` implements `Write`. Passing `&mut output` lets the caller inspect the bytes after the function returns.

| Call | Contents after `read_line` | Bytes returned |
|---|---|---|
| 1 | `"a\n"` | 2 |
| 2 | `"\n"` | 1 |
| 3 | `"b"` | 1 |
| 4 | `""` | 0 |

`read_line` appends to its string and preserves the newline. `clear` resets the length while retaining the allocated storage. Without it the third line would contain all the earlier text too. We use `write!` because `writeln!` would add another newline. The last read returns zero at end of input.

## Count lines, words and UTF-8 bytes
id: text_stats
summary: Count lines, words and UTF-8 bytes from a buffered reader, including a final line without a newline.
difficulty: hard
minutes: 25
concepts: BufRead, io::Result, UTF-8, split_whitespace

Implement `count` for any buffered reader containing valid UTF-8. Return the number of logical lines, whitespace-separated words and bytes, in that order. Count a final unterminated line. Include line endings in the byte count. A trailing newline contributes no extra empty line. Propagate I/O failures with `?`. Read one line at a time.

| Input | Result |
|---|---|
| `""` | `(0, 0, 0)` |
| `"\n"` | `(1, 0, 1)` |
| `"a\r\nb"` | `(2, 2, 4)` |
| `"café au\nlait"` | `(2, 3, 13)` |

The grader supplies the reader and checks the tuple. The next lesson puts this function in a command-line program.

### Hints
- read_line returns bytes including the terminator. Stop when it returns zero.
- Reuse one string. split_whitespace().count() counts words without copying them.

### Starter
```rust
use std::io::{self, BufRead};

fn count<R: BufRead>(mut input: R) -> io::Result<(usize, usize, usize)> {
    Ok((0, 0, 0))
}
```

### Solution
```rust
use std::io::{self, BufRead};

fn count<R: BufRead>(mut input: R) -> io::Result<(usize, usize, usize)> {
    let mut line = String::new();
    let (mut lines, mut words, mut bytes) = (0, 0, 0);
    loop {
        line.clear();
        let n = input.read_line(&mut line)?;
        if n == 0 { break; }
        lines += 1;
        words += line.split_whitespace().count();
        bytes += n;
    }
    Ok((lines, words, bytes))
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(text):
    lines = text.count('\n') + int(bool(text) and not text.endswith('\n'))
    return [lines, len(text.split()), len(text.encode('utf-8'))]


def cases():
    return [{'text': x} for x in ["", "\n", "a\r\nb", "café au\nlait", "東京\t京都\n", "  x   y \n\n", "a\nb\n", "a\u2003b", "one\rword", "x "*10000 + "\nend"]]


def build():
    return Problem(slug="text_stats", title="Count lines, words and UTF-8 bytes", difficulty="hard",
                   summary="BufRead, io::Result, UTF-8, split_whitespace", params=['text'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let text: String = gym_io::arg(args, 0);
        gym_io::timed(move || count(std::io::BufReader::with_capacity(3, text.as_bytes())).unwrap())
    }));
}
```

### Editorial
Count each successful nonzero read once, even when it lacks a trailing LF. A CRLF adds two bytes. The word count uses Unicode whitespace, and the byte count uses the reader's return value. The running time is linear in the input bytes and the reusable buffer grows only to accommodate the longest line.

```rust
use std::io::{self, BufRead};

fn count<R: BufRead>(mut input: R) -> io::Result<(usize, usize, usize)> {
    let mut line = String::new();
    let (mut lines, mut words, mut bytes) = (0, 0, 0);
    loop {
        line.clear();
        let n = input.read_line(&mut line)?;
        if n == 0 { break; }
        lines += 1;
        words += line.split_whitespace().count();
        bytes += n;
    }
    Ok((lines, words, bytes))
}
```

## Run the counter on stdin or a file
id: rust_cli
minutes: 12
summary: Separate command-line arguments from the counting function so files and standard input use the same code.
concepts: Cargo, args_os, stdin, File, BufReader, tests

Put this program in `src/main.rs`. The `count` function is the solution from the previous exercise. Keep your own implementation if you already wrote it.

```rust
use std::env;
use std::fs::File;
use std::io::{self, BufRead, BufReader};

fn count<R: BufRead>(mut input: R) -> io::Result<(usize, usize, usize)> {
    let mut line = String::new();
    let (mut lines, mut words, mut bytes) = (0, 0, 0);
    loop {
        line.clear();
        let n = input.read_line(&mut line)?;
        if n == 0 { break; }
        lines += 1;
        words += line.split_whitespace().count();
        bytes += n;
    }
    Ok((lines, words, bytes))
}

fn main() -> io::Result<()> {
    let totals = match env::args_os().nth(1) {
        Some(path) => count(BufReader::new(File::open(path)?))?,
        None => count(io::stdin().lock())?,
    };
    let (lines, words, bytes) = totals;
    println!("{lines} {words} {bytes}");
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn final_line_without_newline() {
        let input = "café au\nlait".as_bytes();
        assert_eq!(count(input).unwrap(), (2, 3, 13));
    }

    #[test]
    fn invalid_utf8_is_an_error() {
        assert!(count(&[0xffu8][..]).is_err());
    }
}
```

`args_os` yields operating-system strings, which lets the program accept file names that aren't UTF-8. Argument zero normally identifies the executable. `nth(1)` gets the first user argument, if any. `File::open` returns a file handle or an I/O error. `BufReader` buffers reads from that handle. With no argument, `stdin().lock()` provides a buffered reader for standard input.

Run these commands in a POSIX shell from the package directory. Both invocations of the counter print `2 3 13`.

```sh
cargo test
printf 'café au\nlait' | cargo run --quiet
printf 'café au\nlait' > sample.txt
cargo run --quiet -- sample.txt
```

The `--` separates Cargo's arguments from your program's arguments. With no pipe and no file, the program waits for keyboard input until EOF. On macOS and Linux, press Ctrl-D on an empty line.

Add a newline after `lait` in the test input. The expected tuple becomes `(2, 3, 14)`. A missing file fails in `File::open` before counting begins. Invalid UTF-8 fails inside `read_line`. Both errors reach `main` through `?`.

# 11 · Borrowed and owned data
Return text without unnecessary copies and move values out of a borrowed struct without leaving a hole.

## Return either a slice or a new string
id: borrow_or_own
minutes: 10
summary: Use Cow when a function can usually borrow its input but sometimes needs new storage.
concepts: Cow, ToOwned, AsRef, str, borrowing

The counter in chapter 10 reused a string for each line. Suppose you want to clean up a label from that line before printing it. A function that removes a prefix can return `&str`. A function that replaces a character in the middle may need a new string. What should a function return when it can do either?

```rust
use std::borrow::Cow;

fn label(raw: &str) -> Cow<'_, str> {
    let s = raw.trim();
    if s.contains('_') {
        Cow::Owned(s.replace('_', " "))
    } else {
        Cow::Borrowed(s)
    }
}

fn main() {
    let plain = label("  red  ");
    assert!(matches!(plain, Cow::Borrowed("red")));

    let mut edited = label("red_fox");
    assert_eq!(edited, "red fox");
    edited.to_mut().push('!');
    assert_eq!(edited.into_owned(), "red fox!");

    let mut copy = plain;
    copy.to_mut().make_ascii_uppercase();
    assert_eq!(copy, "RED");
    assert!(matches!(copy, Cow::Owned(_)));
}
```

`Cow` means clone on write. Its two variants here contain `&str` and `String`. The trait `ToOwned` associates the borrowed type `str` with its owned counterpart. The lifetime `'_` is inferred from `raw`.

| Input | Operation | Storage returned |
|---|---|---|
| `"  red  "` | Move the start and end of the view | A slice of the input |
| `"red_fox"` | Replace an interior character | A new string |
| Borrowed `"red"` followed by `to_mut()` | Request mutable access | An owned copy |

`to_mut` obtains a mutable reference to the owned form, cloning only when needed. `into_owned` consumes the enum and moves out an existing string or copies a borrowed one. If every caller immediately calls `into_owned`, consider returning `String` directly.

`AsRef<str>` solves a different problem. A parameter such as `s: impl AsRef<str>` lets a function inspect several input types through `s.as_ref()`. Returning a view into an owned argument would still be invalid once the function drops it.

[Read the Cow methods](https://doc.rust-lang.org/std/borrow/enum.Cow.html)

## Normalize CRLF without copying unchanged text
id: normalize_lines
summary: Normalize Windows line endings and borrow unchanged text with Cow.
difficulty: medium
minutes: 15
concepts: Cow, str, UTF-8

Replace every CRLF pair with one LF. Preserve isolated carriage returns, lone newlines and all other text. Return `Cow::Borrowed` when the input has no CRLF pair and `Cow::Owned` otherwise. The grader checks the variant as well as the text.

`"a\r\nb\rc\n"` becomes owned `"a\nb\rc\n"`. The input `"a\rb"` stays borrowed. In `"\r\r\n"` only the last two bytes form a pair.

### Hints
- Search for the complete two-character sequence.
- Use str::replace only on the branch that needs new storage.

### Starter
```rust
use std::borrow::Cow;

fn solve(text: &str) -> Cow<'_, str> {
    Cow::Borrowed(text)
}
```

### Solution
```rust
use std::borrow::Cow;

fn solve(text: &str) -> Cow<'_, str> {
    if text.contains("\r\n") {
        Cow::Owned(text.replace("\r\n", "\n"))
    } else {
        Cow::Borrowed(text)
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(text):
    return ["\r\n" in text, text.replace("\r\n", "\n")]


def cases():
    return [{'text': x} for x in ["", "\n", "\r", "a\rb", "a\r\nb\rc\n",
        "\r\r\n", "é\r\n東京\r\n", "\r\n\r\n", "plain" * 500]]


def build():
    return Problem(slug="normalize_lines", title="Normalize CRLF without copying unchanged text", difficulty="medium",
                   summary="Cow, str, UTF-8", params=['text'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let text: String = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let result = solve(&text);
            (matches!(result, Cow::Owned(_)), result.into_owned())
        })
    }));
}
```

### Editorial
Testing only for a carriage return would allocate on `"a\rb"`. The search and the replacement both use the full pair. Unchanged input takes one scan and no new string.

```rust
use std::borrow::Cow;

fn solve(text: &str) -> Cow<'_, str> {
    if text.contains("\r\n") {
        Cow::Owned(text.replace("\r\n", "\n"))
    } else {
        Cow::Borrowed(text)
    }
}
```

## Move a field through &mut self
id: take_replace
minutes: 9
summary: Use take or replace to transfer ownership while leaving a valid value in the original field.
concepts: mem::take, mem::replace, Option::take, Drop

```rust
use std::mem;

#[derive(Default)]
struct Draft {
    title: String,
    lines: Vec<String>,
    footer: Option<String>,
}

impl Draft {
    fn finish(&mut self) -> (String, Vec<String>) {
        let title = mem::replace(&mut self.title, "Untitled".into());
        let mut lines = mem::take(&mut self.lines);
        if let Some(footer) = self.footer.take() {
            lines.push(footer);
        }
        (title, lines)
    }
}

fn main() {
    let mut draft = Draft {
        title: "Plan".into(),
        lines: vec!["Read".into()],
        footer: Some("End".into()),
    };
    let (name, lines) = draft.finish();
    assert_eq!(name, "Plan");
    assert_eq!(lines, ["Read", "End"]);
    assert_eq!(draft.finish(), ("Untitled".into(), vec![]));
}
```

Replace `mem::take(&mut self.lines)` with `self.lines`. E0507 reports a move out of a borrowed field. The caller still owns the draft and can call `finish` again, so every field must remain initialized.

`mem::replace` installs the value you provide and returns the old one. `mem::take` chooses `Default::default()` as the replacement. For a vector that means an empty vector, while the returned vector keeps the original allocation. `Option::take` leaves `None`. None of these operations needs to clone the old contents.

If you want the draft to keep its allocation, `clear()` drops its elements and retains capacity. If you already have two buffers, `mem::swap` exchanges them without dropping either. For an operation that permanently consumes the draft, a receiver of `self` lets you move its fields directly, provided the struct has no custom `Drop` implementation.

## Undo a temporary change with Drop
id: drop_guard
minutes: 12
summary: Put cleanup in a guard when every exit from a block should restore the same state.
concepts: Drop, RAII, guards, lifetimes, truncate

A formatter builds a path in a reusable string. Formatting a preview adds a suffix temporarily. An early return on a length error must remove the suffix too. A guard can store the original byte length and borrow the string until cleanup.

```rust
struct Suffix<'a> {
    text: &'a mut String,
    end: usize,
}

impl<'a> Suffix<'a> {
    fn append(text: &'a mut String, extra: &str) -> Self {
        let end = text.len();
        text.push_str(extra);
        Self { text, end }
    }
}

impl Drop for Suffix<'_> {
    fn drop(&mut self) {
        self.text.truncate(self.end);
    }
}

fn preview(path: &mut String, limit: usize) -> Result<String, usize> {
    let guard = Suffix::append(path, ".bak");
    let bytes = guard.text.len();
    if bytes > limit {
        return Err(bytes);
    }
    Ok(guard.text.to_uppercase())
}

fn main() {
    let mut path = String::from("café");
    assert_eq!(preview(&mut path, 8), Err(9));
    assert_eq!(path, "café");
    assert_eq!(preview(&mut path, 9).unwrap(), "CAFÉ.BAK");
    assert_eq!(path, "café");
}
```

`"café"` occupies five bytes. Appending `".bak"` adds four. For a limit of 8, Rust constructs `Err(9)` and drops the guard on the way out. For a limit of 9, `to_uppercase` creates an independent string before the guard truncates the original.

`end` was a UTF-8 boundary before the append. It remains one because this code only changes the suffix. If the guard allowed arbitrary edits to the prefix, truncation could cut through a multibyte character. A reusable library would keep the fields private and expose only read access while the guard lives.

Rust calls `Drop::drop` automatically. To release a guard early, move it into `drop(guard)`. A binding named `_guard` stays alive until its scope ends. Writing `let _ = Suffix::append(path, ".bak");` drops the temporary at the end of that statement.

This pattern is called RAII. The same principle releases a `MutexGuard` when it leaves scope. Keep cleanup simple. A process abort can skip destructors entirely.

# 12 · Closures and custom iterators
Choose a closure bound and implement an iterator that yields borrowed pieces of its input.

## Fn, FnMut and FnOnce
id: closure_bounds
minutes: 10
summary: Choose a closure bound from how the callee uses the callback and how the callback uses its captures.
concepts: Fn, FnMut, FnOnce, move, impl Trait

```rust
fn twice<F: FnMut() -> i32>(mut next: F) -> (i32, i32) {
    (next(), next())
}

fn prefixer(prefix: String) -> impl Fn(&str) -> String {
    move |word| format!("{prefix}{word}")
}

fn main() {
    let mut n = 0;
    let pair = twice(|| {
        n += 1;
        n
    });
    assert_eq!(pair, (1, 2));
    assert_eq!(n, 2);

    let tag = prefixer("v".into());
    assert_eq!(tag("1"), "v1");
    assert_eq!(tag("2"), "v2");

    let spare = String::from("fallback");
    let give = move || spare;
    let answer = None::<String>.unwrap_or_else(give);
    assert_eq!(answer, "fallback");
}
```

Read a closure bound as a promise about how the caller can invoke it.

| Bound | Receiver for a call | Example |
|---|---|---|
| `Fn` | Shared access | `tag` reads its owned prefix on each call. |
| `FnMut` | Mutable access | `next` updates a captured counter. |
| `FnOnce` | Can consume the closure | `give` moves the captured string out. |

Every `Fn` also satisfies `FnMut`, and every `FnMut` satisfies `FnOnce`. A function calling a callback at most once can accept `FnOnce`, which admits all three examples. Try passing `give` to a function that needs to call it twice. The first call would already have transferred the string.

`move` controls how the closure captures variables. `tag` owns its prefix but only borrows it during formatting. That is why a `move` closure can still implement `Fn`. The return type `impl Fn` hides the concrete closure type. All return paths must still select the same concrete type.

## Implement Iterator and DoubleEndedIterator
id: iter_impl
minutes: 12
summary: Maintain one region of remaining items so calls from either end can never yield the same item twice.
concepts: Iterator, associated types, DoubleEndedIterator, FusedIterator

```rust
struct Span {
    front: i32,
    end: i32,
}

impl Iterator for Span {
    type Item = i32;

    fn next(&mut self) -> Option<Self::Item> {
        if self.front >= self.end { return None; }
        let n = self.front;
        self.front += 1;
        Some(n)
    }
}

impl DoubleEndedIterator for Span {
    fn next_back(&mut self) -> Option<Self::Item> {
        if self.front >= self.end { return None; }
        self.end -= 1;
        Some(self.end)
    }
}

impl std::iter::FusedIterator for Span {}

fn main() {
    let mut it = Span { front: 3, end: 7 };
    assert_eq!(it.next_back(), Some(6));
    assert_eq!(it.next(), Some(3));
    assert_eq!(it.by_ref().take(1).collect::<Vec<_>>(), [4]);
    assert_eq!(it.rev().collect::<Vec<_>>(), [5]);
}
```

The standard range `3..7` already does this work. Writing out its two operations exposes the contract that makes `rev`, `take` and `collect` work together.

`type Item` is an associated type chosen by the implementation. The bound `I: Iterator<Item = i32>` requires that particular choice. Each call to `next` gets exclusive access to the iterator and returns one item or `None`.

Start with the half-open interval `[3, 7)`. Calling `next_back` decrements the exclusive end before yielding 6. The remaining interval is `[3, 6)`. Calling `next` returns 3 and leaves `[4, 6)`. Both methods must consult both boundaries.

`take` consumes its receiver. `by_ref` lets it consume a temporary mutable reference so the original iterator remains available. `FusedIterator` promises that once `next` returns `None` it will keep returning `None`. The base `Iterator` trait alone permits an iterator to resume.

For a borrowed iterator such as the next exercise, the lifetime in `type Item = &'a [i32]` comes from the input slice. It allows previously yielded items to remain usable across later calls.

## Yield adjacent runs as borrowed slices
id: slice_runs
summary: Implement an iterator that borrows consecutive runs of equal values from a slice.
difficulty: hard
minutes: 25
concepts: Iterator, lifetimes, slices, position

Implement `Iterator` for `Runs`. Each call returns the longest nonempty prefix of equal values still remaining and advances past it. Borrow from the original input. An empty remainder always returns `None`.

For `[2, 2, 1, 2, 2, 2]` the successive results contain `[2, 2]`, `[1]` and `[2, 2, 2]`. The grader keeps earlier slices alive and checks where each begins. Do not sort or allocate a copy.

### Hints
- Use first()? for the empty case. In a function returning Option, ? propagates None.
- Find the first different value with position. If there is none, the whole remainder is one run.

### Starter
```rust
struct Runs<'a> { rest: &'a [i32] }

impl<'a> Iterator for Runs<'a> {
    type Item = &'a [i32];

    fn next(&mut self) -> Option<Self::Item> {
        None
    }
}
```

### Solution
```rust
struct Runs<'a> { rest: &'a [i32] }

impl<'a> Iterator for Runs<'a> {
    type Item = &'a [i32];

    fn next(&mut self) -> Option<Self::Item> {
        let first = self.rest.first()?;
        let end = self.rest.iter().position(|x| x != first)
            .unwrap_or(self.rest.len());
        let (run, rest) = self.rest.split_at(end);
        self.rest = rest;
        Some(run)
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(xs):
    from itertools import groupby
    return [list(group) for _, group in groupby(xs)]


def cases():
    return [{'xs': x} for x in [[], [0], [2, 2, 1, 2, 2, 2], [7]*128, [1,2]*30,
        [-1,-1,0,1,1], [-2**31,2**31-1]]]


def build():
    return Problem(slug="slice_runs", title="Yield adjacent runs as borrowed slices", difficulty="hard",
                   summary="Iterator, lifetimes, slices, position", params=['xs'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let xs: Vec<i32> = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let mut it = Runs { rest: &xs };
            let runs: Vec<_> = it.by_ref().take(xs.len() + 1).collect();
            let mut pos = 0;
            for run in &runs {
                assert!(!run.is_empty() && run.as_ptr() == xs[pos..].as_ptr());
                pos += run.len();
            }
            assert_eq!(pos, xs.len());
            assert!(it.next().is_none() && it.next().is_none());
            runs.into_iter().map(|r| r.to_vec()).collect::<Vec<_>>()
        })
    }));
}
```

### Editorial
The first item equals itself, so a successful call advances at least one element. An element can be inspected at the end of one run and again at the beginning of the next. Across the entire slice this takes linear time and constant iterator storage.

```rust
struct Runs<'a> { rest: &'a [i32] }

impl<'a> Iterator for Runs<'a> {
    type Item = &'a [i32];

    fn next(&mut self) -> Option<Self::Item> {
        let first = self.rest.first()?;
        let end = self.rest.iter().position(|x| x != first)
            .unwrap_or(self.rest.len());
        let (run, rest) = self.rest.split_at(end);
        self.rest = rest;
        Some(run)
    }
}
```

# 13 · Ordered collections and priority queues
Find boundaries in sorted data, ask a tree for neighboring keys and keep a bounded heap.

## Find the last key at or before a value
id: range_queries
minutes: 9
summary: Use partition_point for a sorted slice and a double-ended BTreeMap range for changing keys.
concepts: BTreeMap, range, partition_point, binary_search

```rust
use std::collections::BTreeMap;
use std::ops::Bound::{Excluded, Unbounded};

fn main() {
    let keys = [2, 5, 5, 9];
    let lo = keys.partition_point(|&k| k < 5);
    let hi = keys.partition_point(|&k| k <= 5);
    assert_eq!(&keys[lo..hi], &[5, 5]);
    assert_eq!(keys.binary_search(&7), Err(3));

    let mut chapters = BTreeMap::from([(1, "Intro"), (8, "Types"), (15, "I/O")]);
    assert_eq!(chapters.range(..=10).next_back(), Some((&8, &"Types")));
    assert_eq!(chapters.range(..=0).next_back(), None);
    let next = chapters.range((Excluded(8), Unbounded)).next();
    assert_eq!(next, Some((&15, &"I/O")));
    assert_eq!(chapters.insert(8, "Values"), Some("Types"));
}
```

A partition point is the first position where a predicate changes from true to false. The predicate must already divide the slice into those two groups. For `k < 5` the boundary is 1. For `k <= 5` it is 3. Their difference counts equal elements. A successful `binary_search` may return any matching position when duplicates exist. On failure it returns the insertion position in `Err`.

The tree stores chapter start pages. To find the chapter containing page 10, restrict the keys to `..=10` and ask for the last one. To get the next start strictly after page 8, use `Excluded(8)`. This also works at the largest representable key, where adding one could overflow.

A sorted slice retains duplicates. A map associates one value with each key. The last assertion shows how to recover a value displaced by insertion.

## BinaryHeap and Reverse
id: heap_order
minutes: 9
summary: Choose which item a heap should evict by deciding which one must compare greatest.
concepts: BinaryHeap, Reverse, Ord, tuples

```rust
use std::cmp::Reverse;
use std::collections::BinaryHeap;

fn main() {
    let mut pending = BinaryHeap::new();
    pending.push(Reverse((12, "b")));
    pending.push(Reverse((5, "z")));
    pending.push(Reverse((12, "a")));
    assert_eq!(pending.peek(), Some(&Reverse((5, "z"))));
    assert_eq!(pending.pop(), Some(Reverse((5, "z"))));
    assert_eq!(pending.pop(), Some(Reverse((12, "a"))));

    let scores = BinaryHeap::from([(90, Reverse(4)), (90, Reverse(1))]);
    assert_eq!(scores.peek(), Some(&(90, Reverse(1))));
}
```

`BinaryHeap` is a max-heap. `peek` borrows the greatest item and `pop` removes it. Wrapping a whole tuple in `Reverse` gives the smallest pair first. Tuples compare lexicographically, so the earlier timestamp wins and equal timestamps use the name.

In the second heap, a larger score wins but a smaller ID breaks a tie. Only the second component has its order reversed. This is often simpler than implementing `Ord` by hand. A custom order must agree with equality and be transitive.

There is no general sorted order when you iterate over a heap. Repeated `pop` calls return greatest first. `into_sorted_vec` consumes the heap and returns ascending order under the heap's comparison, including any `Reverse` wrappers.

## Keep the k smallest values and their indices
id: smallest_positions
summary: Use a bounded heap to find the k smallest values and retain their original indices.
difficulty: hard
minutes: 22
concepts: BinaryHeap, tuples, enumerate

Return up to `k` original indices, ordered by ascending value and then ascending index. Retain duplicates. For `[5, 2, 2, 1]` and `k = 3` return `[3, 1, 2]`. For `k = 0` return an empty vector. If k exceeds the length, include every index.

Use a single pass over the input and store at most k candidates between iterations. The grader checks the output. Use the heap size to verify the storage bound yourself.

### Hints
- Store pairs of (value, index) so the largest pair is the worst candidate.
- After each push remove the largest pair if the heap grew beyond k. Finish in ascending order.

### Starter
```rust
use std::collections::BinaryHeap;

fn solve(xs: &[i32], k: usize) -> Vec<usize> {
    Vec::new()
}
```

### Solution
```rust
use std::collections::BinaryHeap;

fn solve(xs: &[i32], k: usize) -> Vec<usize> {
    let mut kept = BinaryHeap::new();
    for (i, &x) in xs.iter().enumerate() {
        kept.push((x, i));
        if kept.len() > k { kept.pop(); }
    }
    kept.into_sorted_vec().into_iter().map(|(_, i)| i).collect()
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(xs, k):
    return sorted(range(len(xs)), key=lambda i: (xs[i], i))[:k]


def cases():
    return [dict(zip(['xs', 'k'], row)) for row in [([], 4), ([5,2,2,1],3), ([2,1],0), ([7,7,7],2),
        ([-2,0,-2,4],9), ([1,-3,-3],1), (list(range(500,-1,-1)),7),
        ([-2**31,2**31-1,0],2)]]


def build():
    return Problem(slug="smallest_positions", title="Keep the k smallest values and their indices", difficulty="hard",
                   summary="BinaryHeap, tuples, enumerate", params=['xs', 'k'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let xs: Vec<i32> = gym_io::arg(args, 0);
        let k: usize = gym_io::arg(args, 1);
        gym_io::timed(move || solve(&xs, k))
    }));
}
```

### Editorial
The ordinary max-heap exposes the largest retained pair. If two candidates have the same value it discards the later one first. An evicted pair already has k better alternatives, so it can never become eligible again. For positive k the time is O(n log(k + 1)).

```rust
use std::collections::BinaryHeap;

fn solve(xs: &[i32], k: usize) -> Vec<usize> {
    let mut kept = BinaryHeap::new();
    for (i, &x) in xs.iter().enumerate() {
        kept.push((x, i));
        if kept.len() > k { kept.pop(); }
    }
    kept.into_sorted_vec().into_iter().map(|(_, i)| i).collect()
}
```

## Sort measurements that include NaN and signed zero
id: float_order
minutes: 11
summary: Use total_cmp for a deterministic floating-point order and decide explicitly where missing readings belong.
concepts: f32, PartialOrd, total_cmp, sort_by, Ordering

Sorting needs a consistent answer for every pair. For floating-point values, `partial_cmp` can return `None`. A missing sensor value represented by NaN can make `partial_cmp(...).unwrap()` panic in the middle of a sort.

```rust
use std::cmp::Ordering;

fn main() {
    let nan = f32::from_bits(0x7fc0_0000);
    assert_eq!(nan.partial_cmp(&2.0), None);
    assert_eq!(-0.0_f32, 0.0);
    assert_eq!((-0.0_f32).total_cmp(&0.0), Ordering::Less);

    let mut samples = [(2.0_f32, "a"), (nan, "b"), (2.0, "c"),
                       (0.0, "d"), (-0.0, "e"), (f32::NEG_INFINITY, "f")];
    samples.sort_by(|a, b| a.0.total_cmp(&b.0));
    assert_eq!(samples.map(|(_, id)| id), ["f", "e", "d", "a", "c", "b"]);

    let bits = (-0.0_f32).to_bits();
    assert_eq!(bits, 0x8000_0000);
    assert!(f32::from_bits(bits).is_sign_negative());
}
```

`total_cmp` distinguishes negative zero from positive zero, even though `==` treats them as equal. `sort_by` is stable, so the equal readings from sensors a and c keep their original order. Use `sort_unstable_by` only when the order of equivalent items is irrelevant or the comparator breaks every tie you care about.

The example constructs a positive NaN from a specific bit pattern. A NaN can also carry a negative sign and then sort before negative infinity. If every NaN represents missing data, filter those readings first or compare the missing flag before comparing the values.

`to_bits` exposes the 32 bits of an `f32`. `from_bits` reverses that operation. Compare `f32::from_bits(0x3f80_0000)`, which is 1.0, with `0x3f80_0000u32 as f32`, which converts the integer's numeric value.

## Rank sensor readings while preserving ties
id: sensor_order
summary: Rank floating-point readings while excluding NaNs and preserving input order for equal values.
difficulty: hard
minutes: 22
concepts: f32, total_cmp, enumerate, stable sorting

The input holds the raw `u32` bit patterns of `f32` readings. Return the original indices of all non-NaN readings in descending `total_cmp` order. Keep both infinities. Positive zero ranks above negative zero. Preserve input order for identical readings. Skip every NaN regardless of its sign or payload.

For `[0x80000000, 0x3f800000, 0x00000000, 0x7fc00000, 0x3f800000]` the readings are negative zero, 1, positive zero, NaN and 1. Return `[1, 4, 2, 0]`. The grader displays the bit patterns as decimal integers.

### Hints
- Enumerate before filtering so indices still refer to the original input.
- For descending order, swap the operands of total_cmp inside a stable sort. Reversing the whole sorted vector reverses ties too.

### Starter
```rust
fn solve(bits: &[u32]) -> Vec<usize> {
    todo!()
}
```

### Solution
```rust
fn solve(bits: &[u32]) -> Vec<usize> {
    let mut readings: Vec<_> = bits.iter().enumerate()
        .map(|(i, &b)| (i, f32::from_bits(b)))
        .filter(|(_, x)| !x.is_nan())
        .collect();
    readings.sort_by(|a, b| b.1.total_cmp(&a.1));
    readings.into_iter().map(|(i, _)| i).collect()
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(bits):
    def key(i):
        b = bits[i]
        return (0xffffffff - b) if b >> 31 else (b + 0x80000000)
    valid = [i for i, b in enumerate(bits) if (b & 0x7fffffff) <= 0x7f800000]
    return sorted(valid, key=key, reverse=True)


def cases():
    return [{'bits': x} for x in [[], [0x80000000,0x3f800000,0,0x7fc00000,0x3f800000],
        [0xff800001,0x7fc00001,0xffffffff], [0xff800000,0x7f800000,0x7fffffff,0xbf800000],
        [0,0x80000000,0x80000000,0], [0xbf800000,0xc0000000,0xbf800000],
        [0x80000001,0x80000000,0,1,0x7f7fffff,0xff7fffff], [7,6,7,6,7]]]


def build():
    return Problem(slug="sensor_order", title="Rank sensor readings while preserving ties", difficulty="hard",
                   summary="f32, total_cmp, enumerate, stable sorting", params=['bits'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let bits: Vec<u32> = gym_io::arg(args, 0);
        gym_io::timed(move || solve(&bits))
    }));
}
```

### Editorial
Filter first so NaNs at either end of the total order are excluded. Reversing the comparison preserves equality for ties. The stable sort keeps equal readings in their input order. Reversing a vector after an ascending sort would put later identical readings first.

```rust
fn solve(bits: &[u32]) -> Vec<usize> {
    let mut readings: Vec<_> = bits.iter().enumerate()
        .map(|(i, &b)| (i, f32::from_bits(b)))
        .filter(|(_, x)| !x.is_nan())
        .collect();
    readings.sort_by(|a, b| b.1.total_cmp(&a.1));
    readings.into_iter().map(|(i, _)| i).collect()
}
```

# 14 · Conversions and error types
Define which conversions can fail and preserve the underlying error when you add context.

## From, TryFrom and FromStr
id: rust_conversions
minutes: 10
summary: Keep a type valid by routing construction through one checked conversion.
concepts: From, TryFrom, FromStr, newtype, validation

```rust
use std::str::FromStr;

#[derive(Debug, PartialEq)]
struct Percent(u8);

impl TryFrom<u8> for Percent {
    type Error = &'static str;

    fn try_from(n: u8) -> Result<Self, Self::Error> {
        if n <= 100 { Ok(Self(n)) } else { Err("range") }
    }
}

impl From<Percent> for u8 {
    fn from(value: Percent) -> Self { value.0 }
}

impl FromStr for Percent {
    type Err = &'static str;

    fn from_str(s: &str) -> Result<Self, Self::Err> {
        let n = s.parse::<u8>().map_err(|_| "number")?;
        n.try_into()
    }
}

fn main() {
    let p: Percent = "75".parse().unwrap();
    assert_eq!(u8::from(p), 75);
    assert_eq!("101".parse::<Percent>(), Err("range"));
    assert_eq!("300".parse::<Percent>(), Err("number"));
}
```

A type alias such as `type Percent = u8` would accept every byte. A tuple struct introduces a distinct type. Put it in a module, make the struct public and keep its field private to control construction outside the module.

Converting any valid percentage into a byte is infallible, so that direction implements `From`. Going the other way can fail and uses `TryFrom`. These implementations also supply `Into` and `TryInto` in their respective directions. The return type of `from_str` tells Rust what `n.try_into()` must produce.

`"101"` is a byte but outside the chosen range. `"300"` cannot even be represented by a byte. If both should be reported as range failures, choose a wider intermediate type and define what happens beyond its limits.

`FromStr` does not tie the lifetime of its output to the input text. Use an ordinary function with an explicit input lifetime when the parsed value should retain a borrowed field.

## Implement FromStr for a version number
id: parse_version
summary: Parse a two-part version with FromStr and report which field failed.
difficulty: medium
minutes: 20
concepts: FromStr, TryFrom, Result, parsing

Implement `FromStr` for `Version(major, minor)`. Accept exactly two nonempty fields separated by one period. Check that shape first. Then parse each field as ASCII decimal digits fitting in `u8`. Leading zeros are allowed. Reject signs and whitespace. Report the first invalid field, starting on the left.

`"02.010"` gives `Version(2, 10)`. `"2."` and `"x.1.2"` give `Shape`. `"+1.0"` gives `Major`. `"1.256"` gives `Minor`. The grader prints a normalized version or the error name.

### Hints
- Use split_once and reject empty fields and extra periods before parsing.
- Rust accepts a leading plus in an unsigned parse. Check bytes with is_ascii_digit before parsing.

### Starter
```rust
use std::str::FromStr;

struct Version(u8, u8);
#[derive(Debug)]
enum Error { Shape, Major, Minor }

impl FromStr for Version {
    type Err = Error;

    fn from_str(s: &str) -> Result<Self, Self::Err> {
        Err(Error::Shape)
    }
}
```

### Solution
```rust
use std::str::FromStr;

struct Version(u8, u8);
#[derive(Debug)]
enum Error { Shape, Major, Minor }

impl FromStr for Version {
    type Err = Error;

    fn from_str(s: &str) -> Result<Self, Self::Err> {
        fn field(s: &str) -> Option<u8> {
            if !s.bytes().all(|b| b.is_ascii_digit()) { return None; }
            s.parse().ok()
        }
        let (a, b) = s.split_once('.').ok_or(Error::Shape)?;
        if a.is_empty() || b.is_empty() || b.contains('.') {
            return Err(Error::Shape);
        }
        Ok(Self(field(a).ok_or(Error::Major)?, field(b).ok_or(Error::Minor)?))
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(text):
    parts = text.split('.')
    if len(parts) != 2 or not all(parts):
        return 'Shape'
    for p, error in zip(parts, ['Major', 'Minor']):
        if not p.isascii() or not p.isdigit() or int(p) > 255:
            return error
    return '.'.join(str(int(p)) for p in parts)


def cases():
    return [{'text': x} for x in ["02.010", "255.0", "0.255", "2.", ".3", "1", "x.1.2", "+1.0",
        "1.256", " 1.2", "1. 2", "1.-3", "١.2", "256.x", "a.", "1.1."]]


def build():
    return Problem(slug="parse_version", title="Implement FromStr for a version number", difficulty="medium",
                   summary="FromStr, TryFrom, Result, parsing", params=['text'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let text: String = gym_io::arg(args, 0);
        gym_io::timed(move || match text.parse::<Version>() {
            Ok(Version(a, b)) => format!("{a}.{b}"),
            Err(err) => format!("{err:?}"),
        })
    }));
}
```

### Editorial
A helper returns `Option<u8>` because the caller, which knows the field position, chooses the error. Converting a failed parse with `.ok()` intentionally discards its details here. The next example preserves them.

```rust
use std::str::FromStr;

struct Version(u8, u8);
#[derive(Debug)]
enum Error { Shape, Major, Minor }

impl FromStr for Version {
    type Err = Error;

    fn from_str(s: &str) -> Result<Self, Self::Err> {
        fn field(s: &str) -> Option<u8> {
            if !s.bytes().all(|b| b.is_ascii_digit()) { return None; }
            s.parse().ok()
        }
        let (a, b) = s.split_once('.').ok_or(Error::Shape)?;
        if a.is_empty() || b.is_empty() || b.contains('.') {
            return Err(Error::Shape);
        }
        Ok(Self(field(a).ok_or(Error::Major)?, field(b).ok_or(Error::Minor)?))
    }
}
```

## Keep a chain of errors
id: error_source
minutes: 10
summary: Keep the original error as data while attaching the position where it occurred.
concepts: std::error::Error, Display, source, dyn, map_err

```rust
use std::{error::Error, fmt, num::ParseIntError};

#[derive(Debug)]
struct BadLine {
    line: usize,
    cause: ParseIntError,
}

impl fmt::Display for BadLine {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "invalid integer on line {}", self.line)
    }
}

impl Error for BadLine {
    fn source(&self) -> Option<&(dyn Error + 'static)> {
        Some(&self.cause)
    }
}

fn numbers(input: &str) -> Result<Vec<i32>, BadLine> {
    input.lines().enumerate().map(|(i, line)| {
        line.parse().map_err(|cause| BadLine { line: i + 1, cause })
    }).collect()
}

fn main() {
    let e = numbers("42\nx\n7").unwrap_err();
    assert_eq!(e.line, 2);
    assert_eq!(e.to_string(), "invalid integer on line 2");
    let cause = e.source().unwrap();
    assert!(cause.is::<ParseIntError>());
    println!("{e}: {cause}");
}
```

The parser knows why a number failed. The loop knows which line was being read. The closure in `map_err` has access to both. It constructs a `BadLine` only when parsing fails.

`Debug` supports diagnostics during development. `Display` gives a short message. `source` lets a caller inspect the underlying cause without parsing that message. The outer message omits the cause so a reporter walking the chain can print each level once.

The `'static` bound here applies to the underlying error type. The returned reference still borrows `self`. A library caller can inspect `BadLine.line` directly, while an application that simply reports many different failures can use `Result<(), Box<dyn Error>>` and propagate them with `?`.

# 15 · Const generics and state in types
Use the type system to enforce array dimensions and restrict which methods are available at each stage.

## Make dimensions part of the signature
id: array_sizes
minutes: 11
summary: Use const parameters to preserve the length of an array across a generic function.
concepts: const generics, arrays, std::array::from_fn, generic types

```rust
fn pairs<T, U, const N: usize>(a: [T; N], b: [U; N]) -> [(T, U); N] {
    let mut iter = a.into_iter().zip(b);
    std::array::from_fn(|_| iter.next().unwrap())
}

fn main() {
    let entries = pairs([String::from("a"), String::from("b")], [7, 9]);
    assert_eq!(entries[1], ("b".to_owned(), 9));
    let empty: [(i32, bool); 0] = pairs([], []);
    assert!(empty.is_empty());

    let labels: [String; 3] = std::array::from_fn(|i| format!("x{i}"));
    assert_eq!(labels, ["x0", "x1", "x2"]);
}
```

The parameters `T` and `U` stand for types. `const N: usize` stands for a value known at compile time. Both parameters use the same `N`. Try changing the right input to `[7]`. Rust rejects the call before the function runs.

`zip` normally ends when the shorter iterator ends. Here both inputs contain exactly N items. `from_fn` calls its closure once per index in ascending order, so all N calls to `next` succeed. For length zero the closure is never called. This is the reason the `unwrap` is justified.

The inputs move into the iterators. The output owns the original strings without cloning. To create several independent empty strings use `std::array::from_fn(|_| String::new())` with a length supplied by the expected array type.

## Rotate a fixed array without cloning
id: rotate_array
summary: Rotate a fixed-size array of any length without copying or cloning its elements.
difficulty: medium
minutes: 20
concepts: const generics, moves, arrays, rotation

Implement `rotate` for any element type and any array length, including zero. Move the first `amount` items to the end, wrapping the amount by the array length. Preserve the array type. Avoid `Copy`, `Clone` and heap allocation. The grader instantiates several lengths and a type that implements neither copying nor cloning.

Rotating `["a","b","c"]` left by 4 gives `["b","c","a"]`. Rotating an empty array by 3 returns an empty array.

### Hints
- Array methods include the methods of slices. Look at rotate_left.
- A rotation by more than the slice length panics. Guard zero length before computing the remainder.

### Starter
```rust
fn rotate<T, const N: usize>(mut xs: [T; N], amount: usize) -> [T; N] {
    xs
}
```

### Solution
```rust
fn rotate<T, const N: usize>(mut xs: [T; N], amount: usize) -> [T; N] {
    if N != 0 {
        xs.rotate_left(amount % N);
    }
    xs
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(xs, amount):
    n = amount % len(xs) if xs else 0
    return xs[n:] + xs[:n]


def cases():
    return [dict(zip(['xs', 'amount'], row)) for row in [([], 3), (["x"], 400), (["a","b","c"], 4), (["1","2","3"], 0),
        (["a","b","c"], 3), (["a","b","c","d","e"], 12)]]


def build():
    return Problem(slug="rotate_array", title="Rotate a fixed array without cloning", difficulty="medium",
                   summary="const generics, moves, arrays, rotation", params=['xs', 'amount'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let xs: Vec<String> = gym_io::arg(args, 0);
        let amount: usize = gym_io::arg(args, 1);
        gym_io::timed(move || {
            struct Token(String);
            fn run<const N: usize>(xs: Vec<String>, amount: usize) -> Vec<String> {
                let array: [String; N] = xs.try_into().unwrap();
                rotate(array.map(Token), amount).into_iter().map(|t| t.0).collect()
            }
            match xs.len() {
                0 => run::<0>(xs, amount),
                1 => run::<1>(xs, amount),
                3 => run::<3>(xs, amount),
                5 => run::<5>(xs, amount),
                _ => unreachable!(),
            }
        })
    }));
}
```

### Editorial
Rotation rearranges values inside the same array. The slice method works on any T, and the input parameter owns the array, so mutating it requires no extra trait bounds. The empty case skips the division.

```rust
fn rotate<T, const N: usize>(mut xs: [T; N], amount: usize) -> [T; N] {
    if N != 0 {
        xs.rotate_left(amount % N);
    }
    xs
}
```

## Make an invalid method call a compile error
id: typed_state
minutes: 10
summary: Consume a value when its state changes and expose operations only on the type that supports them.
concepts: typestate, generics, ownership, impl

```rust
struct Draft;
struct Signed { author: String }
struct Letter<S> { body: String, state: S }

impl Letter<Draft> {
    fn new(body: String) -> Self {
        Self { body, state: Draft }
    }

    fn sign(self, author: String) -> Letter<Signed> {
        Letter { body: self.body, state: Signed { author } }
    }
}

impl<S> Letter<S> {
    fn len(&self) -> usize { self.body.len() }
}

impl Letter<Signed> {
    fn render(&self) -> String {
        format!("{}\n— {}", self.body, self.state.author)
    }
}

fn main() {
    let draft = Letter::new("Hello".into());
    assert_eq!(draft.len(), 5);
    let signed = draft.sign("Sam".into());
    assert_eq!(signed.render(), "Hello\n— Sam");
}
```

`Letter<Draft>` and `Letter<Signed>` are different types. The empty struct `Draft` needs no data. The signed state contains a real name, so `render` can access it without unwrapping an optional field.

Try `draft.render()` before signing. E0599 says that no such method exists for that type. Try `draft.len()` after signing. E0382 says that signing already moved the draft. These are different diagnostics with different fixes.

This technique is called typestate. It works well when the order of operations is fixed in the program. If a file contains a mixture of drafts and signed letters, an enum and a runtime `match` may be a better fit. A signature here records a name only. If an empty name is invalid, the transition must validate it too.

# 16 · Declarative macros and testing
Read macro patterns, expand repetitions and test that an expression is evaluated exactly once.

## Read a macro_rules definition
id: macro_syntax
minutes: 10
summary: Match expressions as syntax and expand them into an ordinary Rust block.
concepts: macro_rules, metavariables, repetition, hygiene

```rust
macro_rules! strings {
    ($($item:expr),* $(,)?) => {{
        let mut out: Vec<String> = Vec::new();
        $(out.push(($item).to_string());)*
        out
    }};
}

fn main() {
    let out = 10;
    let labels = strings![out + 1, true, "end",];
    assert_eq!(labels, ["11", "true", "end"]);
    assert_eq!(out, 10);
}
```

`macro_rules!` defines a macro by matching tokens. The outer parentheses on the left delimit one pattern. `$item:expr` captures one expression. `$(...),*` repeats it zero or more times separated by commas. `$(,)?` accepts one optional trailing comma. The names after `$` in this example belong to the macro language.

On the right, the outer braces delimit the expansion. The inner braces produce a scope and make the expansion a single expression. The repetition generates one `push` per captured expression. Each call to `to_string` is checked separately, so the three arguments need not have the same type.

The temporary `out` inside the expansion is distinct from the caller's `out`. This is an example of macro hygiene. The caller's `out + 1` still evaluates to 11. If the inputs all share one type and the number of arguments is fixed, an ordinary function is often easier to read and test.

## Test evaluation order and short-circuiting
id: macro_tests
minutes: 9
summary: Use a side effect in a test to detect duplicate evaluation in a macro expansion.
concepts: macros, cfg(test), assertions, side effects

```rust
macro_rules! square {
    ($value:expr) => {{
        let once = $value;
        once * once
    }};
}

fn main() {
    assert_eq!(square!(1 + 2), 9);
}

#[cfg(test)]
mod tests {
    #[test]
    fn evaluates_once() {
        let mut calls = 0;
        let result = square!({ calls += 1; 4 });
        assert_eq!((result, calls), (16, 1));
    }
}
```

Replace the expansion body with `$value * $value`. The arithmetic check in `main` passes. Run `cargo test` and the call count becomes 2. The block that increments `calls` was inserted twice.

Binding a temporary works because this example multiplies integers, which are `Copy`. For a type whose multiplication consumes both operands, using the temporary twice can still be a move error. A macro expands before type checking. It cannot make an invalid move legal.

A second useful test puts a side effect in a branch that must stay unevaluated. The operators `&&` and `||` have this property. A call to a function taking two ordinary boolean arguments evaluates both arguments before the function starts.

## Write a short-circuiting all! macro
id: all_macro
summary: Write a declarative macro that stops evaluating boolean expressions at the first false value.
difficulty: medium
minutes: 20
concepts: macro_rules, repetition, boolean logic

Implement `all!` for zero or more comma-separated boolean expressions with an optional trailing comma. Evaluate each expression once in order and stop at the first false one. The empty invocation evaluates to true.

For `all!(true, false, true)` the grader expects false and observes calls 0 and 1 only. It also tries a single block expression and a variable number of arguments. The grader displays the result together with the indices evaluated.

### Hints
- The identity value for logical AND is true.
- Repeat an operator and its following expression together so the empty case has no dangling operator.

### Starter
```rust
macro_rules! all {
    ($($item:expr),* $(,)?) => { true };
}
```

### Solution
```rust
macro_rules! all {
    ($($item:expr),* $(,)?) => { true $(&& ($item))* };
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(xs):
    visited = []
    for i, x in enumerate(xs):
        visited.append(i)
        if not x:
            return [False, visited]
    return [True, visited]


def cases():
    return [{'xs': x} for x in [[], [True], [False], [True,False,True], [False,True,True],
        [True,True,True], [True,True,True,False,True]]]


def build():
    return Problem(slug="all_macro", title="Write a short-circuiting all! macro", difficulty="medium",
                   summary="macro_rules, repetition, boolean logic", params=['xs'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let xs: Vec<bool> = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let mut visited: Vec<usize> = vec![];
            let mut get = |i: usize| { visited.push(i); xs[i] };
            let result = match xs.len() {
                0 => all!(),
                1 => all!({ get(0) }),
                3 => all!(get(0), get(1), get(2),),
                5 => all!(get(0), get(1), get(2), get(3), get(4)),
                _ => unreachable!(),
            };
            (result, visited)
        })
    }));
}
```

### Editorial
For three arguments the expansion is `true && (a) && (b) && (c)`. Rust's own short-circuit rule prevents later evaluations. An empty repetition leaves just `true`. Each captured expression appears once.

```rust
macro_rules! all {
    ($($item:expr),* $(,)?) => { true $(&& ($item))* };
}
```

# 17 · Binary I/O and byte order
Read and write fixed-width integers, seek inside a buffer and distinguish end of input from a truncated record.

## Read a binary header with Cursor
id: byte_order
minutes: 10
summary: Use explicit byte order for binary data and read_exact for a fixed-size field.
concepts: std::io, Cursor, Seek, Read, endianness

```rust
use std::io::{self, Cursor, Read, Seek, SeekFrom, Write};

fn main() -> io::Result<()> {
    let mut file = Cursor::new(Vec::new());
    file.write_all(b"RS")?;
    file.write_all(&0u16.to_be_bytes())?;
    file.write_all(b"cat")?;

    file.seek(SeekFrom::Start(2))?;
    file.write_all(&3u16.to_be_bytes())?;
    assert_eq!(file.position(), 4);
    assert_eq!(file.get_ref(), b"RS\x00\x03cat");

    file.seek(SeekFrom::Start(2))?;
    let mut bytes = [0; 2];
    file.read_exact(&mut bytes)?;
    assert_eq!(u16::from_be_bytes(bytes), 3);
    assert_eq!(u16::from_le_bytes(bytes), 768);

    let mut payload = [0; 3];
    file.read_exact(&mut payload)?;
    assert_eq!(&payload, b"cat");
    Ok(())
}
```

A `Cursor<Vec<u8>>` stores bytes and a position. Its `Read`, `Write` and `Seek` implementations let us exercise file operations in memory. Start with a two-byte tag and leave a two-byte placeholder for the length. After writing the payload, seek back and overwrite just the length.

| Offset | Bytes in hex | Meaning |
|---|---|---|
| 0..2 | 52 53 | ASCII letters R and S |
| 2..4 | 00 03 | Length, most significant byte first |
| 4..7 | 63 61 74 | Payload |

Reading `00 03` in big-endian order gives `0 × 256 + 3`. Little-endian gives `0 + 3 × 256`. Use the format's specified order even when your machine uses the other one.

`write_all` keeps writing until all bytes have been accepted or an error occurs. `read_exact` fills the supplied buffer or reports failure. Use `get_ref` to inspect the storage without moving the cursor, or `into_inner` to take ownership when finished.

## Short reads and the end of a stream
id: read_records
minutes: 10
summary: Separate a clean end between records from a short read inside a record.
concepts: Read, ErrorKind, UnexpectedEof, BufReader

```rust
use std::io::{self, Read, BufReader, ErrorKind};

fn byte<R: Read>(input: &mut R) -> io::Result<Option<u8>> {
    let mut b = [0; 1];
    loop {
        match input.read(&mut b) {
            Ok(0) => return Ok(None),
            Ok(_) => return Ok(Some(b[0])),
            Err(e) if e.kind() == ErrorKind::Interrupted => continue,
            Err(e) => return Err(e),
        }
    }
}

fn main() -> io::Result<()> {
    let mut r = BufReader::with_capacity(2, &b"abc"[..]);
    assert_eq!(byte(&mut r)?, Some(b'a'));
    let mut pair = [0; 2];
    r.read_exact(&mut pair)?;
    assert_eq!(&pair, b"bc");
    assert_eq!(byte(&mut r)?, None);

    let mut short = &b"x"[..];
    let err = short.read_exact(&mut pair).unwrap_err();
    assert_eq!(err.kind(), ErrorKind::UnexpectedEof);
    Ok(())
}
```

A request for 4,096 bytes can succeed with just ten. Process only the first `n` bytes returned by `read`. A successful short read is not by itself evidence that the next read will be empty. When a nonempty buffer receives zero bytes, this reader treats it as the end of input.

The one-byte helper has three outcomes. `Ok(Some(b))` starts a record. `Ok(None)` ends the loop between records. `Err(e)` carries an actual read failure. The `Interrupted` case retries because no result was delivered. Once the first byte has arrived, use `read_exact` for the rest of a fixed-size record. It retries interrupted reads internally.

After a failed `read_exact`, do not interpret the partially filled buffer. A reader may already have consumed some input, so blindly retrying the entire record can lose alignment.

## Read length-prefixed UTF-8 records
id: decode_records
summary: Read length-prefixed UTF-8 records while handling short reads, size limits and truncated input.
difficulty: hard
minutes: 28
concepts: Read, read_exact, UTF-8, byte order

A record begins with a two-byte big-endian length followed by exactly that many bytes of UTF-8 text. Implement `decode` for any `Read`. An empty stream returns an empty list, and a zero-length record returns an empty string. Read until EOF between records.

Report the first error. A partial header or payload gives `"short"`. A length over 1024 gives `"large"` before reading its payload. A complete invalid UTF-8 payload gives `"utf8"`. Return `"io"` for other I/O errors and retry interrupted reads. The grader supplies the helper `first` in your starter. The bytes `[0, 2, 195, 169, 0, 0]` give `["é", ""]`. The grader displays an error as a single string prefixed with `error:`.

### Hints
- After first returns a byte, read exactly one more byte and use u16::from_be_bytes.
- Check the size before allocating. String::from_utf8 takes ownership of a Vec<u8>.

### Starter
```rust
use std::io::{Read, ErrorKind};

fn first<R: Read>(r: &mut R) -> Result<Option<u8>, &'static str> {
    let mut b = [0];
    loop {
        match r.read(&mut b) {
            Ok(0) => return Ok(None),
            Ok(_) => return Ok(Some(b[0])),
            Err(e) if e.kind() == ErrorKind::Interrupted => continue,
            Err(_) => return Err("io"),
        }
    }
}

fn decode<R: Read>(mut r: R) -> Result<Vec<String>, &'static str> {
    Ok(Vec::new())
}
```

### Solution
```rust
use std::io::{Read, ErrorKind};

fn first<R: Read>(r: &mut R) -> Result<Option<u8>, &'static str> {
    let mut b = [0];
    loop {
        match r.read(&mut b) {
            Ok(0) => return Ok(None),
            Ok(_) => return Ok(Some(b[0])),
            Err(e) if e.kind() == ErrorKind::Interrupted => continue,
            Err(_) => return Err("io"),
        }
    }
}

fn decode<R: Read>(mut r: R) -> Result<Vec<String>, &'static str> {
    let kind = |e: std::io::Error| {
        if e.kind() == ErrorKind::UnexpectedEof { "short" } else { "io" }
    };
    let mut out = Vec::new();
    while let Some(high) = first(&mut r)? {
        let mut low = [0];
        r.read_exact(&mut low).map_err(kind)?;
        let n = u16::from_be_bytes([high, low[0]]) as usize;
        if n > 1024 { return Err("large"); }
        let mut data = vec![0; n];
        r.read_exact(&mut data).map_err(kind)?;
        out.push(String::from_utf8(data).map_err(|_| "utf8")?);
    }
    Ok(out)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(data):
    raw = bytes(data)
    out, pos = [], 0
    while pos < len(raw):
        if len(raw) - pos < 2:
            return ['error:short']
        n = int.from_bytes(raw[pos:pos+2], 'big')
        pos += 2
        if n > 1024:
            return ['error:large']
        if pos+n > len(raw):
            return ['error:short']
        try:
            out.append(raw[pos:pos+n].decode())
        except UnicodeDecodeError:
            return ['error:utf8']
        pos += n
    return out


def cases():
    return [{'data': x} for x in [[], [0,0], [0], [1,0,1], [0,2,195,169,0,0], [0,1,255],
        [0,2,255], [0,1,65,0], [4,1], [4,0]+[65]*1024, [0,1,255,255,255],
        [0,3,97,98,99,0,1,120], [0,3,230,157,177]]]


def build():
    return Problem(slug="decode_records", title="Read length-prefixed UTF-8 records", difficulty="hard",
                   summary="Read, read_exact, UTF-8, byte order", params=['data'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let data: Vec<u8> = gym_io::arg(args, 0);
        gym_io::timed(move || {
            struct Short<'a>(&'a [u8], bool);
            impl std::io::Read for Short<'_> {
                fn read(&mut self, buf: &mut [u8]) -> std::io::Result<usize> {
                    self.1 = !self.1;
                    if self.1 { return Err(std::io::ErrorKind::Interrupted.into()); }
                    let n = buf.len().min(1);
                    std::io::Read::read(&mut self.0, &mut buf[..n])
                }
            }
            decode(Short(&data, false)).unwrap_or_else(|e| vec![format!("error:{e}")])
        })
    }));
}
```

### Editorial
A one-byte read decides whether another header exists. Once it does, EOF means truncation. The size limit is enforced before allocation. `read_exact` works even when a reader supplies only one byte per successful call. UTF-8 validation happens after the full payload arrives.

```rust
use std::io::{Read, ErrorKind};

fn first<R: Read>(r: &mut R) -> Result<Option<u8>, &'static str> {
    let mut b = [0];
    loop {
        match r.read(&mut b) {
            Ok(0) => return Ok(None),
            Ok(_) => return Ok(Some(b[0])),
            Err(e) if e.kind() == ErrorKind::Interrupted => continue,
            Err(_) => return Err("io"),
        }
    }
}

fn decode<R: Read>(mut r: R) -> Result<Vec<String>, &'static str> {
    let kind = |e: std::io::Error| {
        if e.kind() == ErrorKind::UnexpectedEof { "short" } else { "io" }
    };
    let mut out = Vec::new();
    while let Some(high) = first(&mut r)? {
        let mut low = [0];
        r.read_exact(&mut low).map_err(kind)?;
        let n = u16::from_be_bytes([high, low[0]]) as usize;
        if n > 1024 { return Err("large"); }
        let mut data = vec![0; n];
        r.read_exact(&mut data).map_err(kind)?;
        out.push(String::from_utf8(data).map_err(|_| "utf8")?);
    }
    Ok(out)
}
```

# 18 · Time and child processes
Measure elapsed time, calculate deadlines and run a program with explicit arguments.

## Duration, Instant and SystemTime
id: rust_time
minutes: 10
summary: Represent intervals with Duration, measure elapsed time with Instant and use SystemTime for wall-clock timestamps.
concepts: std::time, Duration, Instant, SystemTime

```rust
use std::time::{Duration, Instant, UNIX_EPOCH};

fn main() {
    let budget = Duration::from_millis(1250);
    assert_eq!(budget.as_secs(), 1);
    assert_eq!(budget.subsec_millis(), 250);
    assert_eq!(budget.as_millis(), 1250);

    let start = Instant::now();
    let deadline = start.checked_add(budget).unwrap();
    let now = start + Duration::from_millis(900);
    assert_eq!(deadline.checked_duration_since(now),
               Some(Duration::from_millis(350)));
    assert_eq!(now.checked_duration_since(deadline), None);

    let before = UNIX_EPOCH - Duration::from_secs(3);
    let error = before.duration_since(UNIX_EPOCH).unwrap_err();
    assert_eq!(error.duration().as_secs(), 3);
}
```

A `Duration` is nonnegative. `as_secs` gives whole seconds, `subsec_millis` gives the millisecond part within a second, and `as_millis` returns the total whole milliseconds as `u128`. A 1,250 ms delay has a fractional component of 250 ms.

`Instant` is for elapsed time within a running program. There is no portable calendar date to extract from it. The example constructs a later instant by addition, which makes the assertion independent of scheduling. In real code, `start.elapsed()` measures how long the work took.

`SystemTime` can represent a date relative to the Unix epoch. The wall clock can move backward. Its `duration_since` therefore returns a `Result`. For a deadline stored as an `Instant`, use `checked_duration_since` if you need to distinguish a past instant from an exactly equal one. Use `saturating_duration_since` if both mean zero time left.

## Fit retry delays into a time budget
id: retry_delays
summary: Calculate capped retry delays that fit within a time budget using Duration.
difficulty: medium
minutes: 20
concepts: Duration, checked_sub, saturating_mul, min

Return the delays in whole milliseconds for up to `attempts` retries. Start at `min(initial, cap)`. Double each delay up to the cap. Include a delay only when it fits in the remaining budget. Stop on the first one that would exceed it. Exact fits count. Use `Duration` for the calculation.

For `initial = 3`, `cap = 10`, `budget = 29` and `attempts = 8` return `[3, 6, 10, 10]`. Inputs are nonnegative, each millisecond argument fits in `u32` and there are at most 100 attempts. A zero delay still consumes one attempt.

### Hints
- Use a bounded for loop so a zero delay cannot make the loop infinite.
- Use checked_sub on the remaining Duration before appending a delay.

### Starter
```rust
use std::time::Duration;

fn solve(initial: u64, cap: u64, budget: u64, attempts: usize) -> Vec<u64> {
    Vec::new()
}
```

### Solution
```rust
use std::time::Duration;

fn solve(initial: u64, cap: u64, budget: u64, attempts: usize) -> Vec<u64> {
    let cap = Duration::from_millis(cap);
    let mut delay = Duration::from_millis(initial).min(cap);
    let mut left = Duration::from_millis(budget);
    let mut out = Vec::new();
    for _ in 0..attempts {
        match left.checked_sub(delay) {
            Some(rest) => left = rest,
            None => break,
        }
        out.push(delay.as_millis() as u64);
        delay = delay.saturating_mul(2).min(cap);
    }
    out
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(initial, cap, budget, attempts):
    out = []
    for _ in range(attempts):
        delay = min(initial, cap)
        if delay > budget:
            break
        out.append(delay)
        initial = 2 * delay
        budget -= delay
    return out


def cases():
    return [dict(zip(['initial', 'cap', 'budget', 'attempts'], row)) for row in [(3,10,29,8),(3,10,28,8),(8,5,10,9),(1,4,0,3),(0,5,1,4),
        (1,0,0,2),(1,100,9,0),(1,10,1,1),(2**31,2**32-1,2**32-1,3)]]


def build():
    return Problem(slug="retry_delays", title="Fit retry delays into a time budget", difficulty="medium",
                   summary="Duration, checked_sub, saturating_mul, min", params=['initial', 'cap', 'budget', 'attempts'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let initial: u64 = gym_io::arg(args, 0);
        let cap: u64 = gym_io::arg(args, 1);
        let budget: u64 = gym_io::arg(args, 2);
        let attempts: usize = gym_io::arg(args, 3);
        gym_io::timed(move || solve(initial, cap, budget, attempts))
    }));
}
```

### Editorial
The budget after each accepted delay is the previous remainder minus that delay. A failed subtraction ends the schedule. Converting the millisecond count to `u64` is safe because each delay is at most the given cap. No real sleeping is necessary.

```rust
use std::time::Duration;

fn solve(initial: u64, cap: u64, budget: u64, attempts: usize) -> Vec<u64> {
    let cap = Duration::from_millis(cap);
    let mut delay = Duration::from_millis(initial).min(cap);
    let mut left = Duration::from_millis(budget);
    let mut out = Vec::new();
    for _ in 0..attempts {
        match left.checked_sub(delay) {
            Some(rest) => left = rest,
            None => break,
        }
        out.push(delay.as_millis() as u64);
        delay = delay.saturating_mul(2).min(cap);
    }
    out
}
```

## Pass arguments to a child process
id: rust_process
minutes: 9
summary: Distinguish failure to start a process from an unsuccessful exit after it starts.
concepts: std::process, Command, ExitStatus, OsString, env

This example starts a second copy of its own executable. The child branch exits before it can start another copy.

```rust
use std::{env, io, process::Command};

fn main() -> io::Result<()> {
    let mut args = env::args_os().skip(1);
    if args.next().as_deref() == Some(std::ffi::OsStr::new("--child")) {
        let value = args.next().unwrap();
        println!("{}", value.to_string_lossy());
        return Ok(());
    }

    let output = Command::new(env::current_exe()?)
        .arg("--child")
        .arg("two words")
        .output()?;
    assert!(output.status.success());
    assert_eq!(String::from_utf8(output.stdout).unwrap().trim_end(), "two words");
    assert!(output.stderr.is_empty());
    Ok(())
}
```

`Command::new` takes the executable path. Each `arg` supplies one argument. `"two words"` reaches the child as one value. Putting quote characters around it yourself would change the argument. No shell is needed here.

`output()?` waits for the program and captures stdout and stderr as separate byte vectors. The `?` handles an operating-system failure such as a missing executable. A child can run successfully from the operating system's perspective and still return exit code 1. Check `output.status.success()` before using the result.

Use `status` when the child should inherit the terminal and you only need the exit status. Use `spawn` for a `Child` handle when you need to do other work before calling `wait`. Capturing all output in memory is appropriate here because the child prints one short line.

# 19 · Network addresses and streams
Parse numeric endpoints and exchange messages using the same Read and Write traits as files.

## IPv4, IPv6 and SocketAddr
id: socket_addresses
minutes: 9
summary: Parse an endpoint as a typed value so formatting, comparison and port access work for either address family.
concepts: std::net, IpAddr, SocketAddr, FromStr

```rust
use std::net::{IpAddr, Ipv6Addr, SocketAddr};

fn main() {
    let a: SocketAddr = "127.0.0.1:8080".parse().unwrap();
    let b: SocketAddr = "[0:0:0:0:0:0:0:1]:8080".parse().unwrap();
    assert!(a.ip().is_loopback());
    assert_eq!(b.ip(), IpAddr::V6(Ipv6Addr::LOCALHOST));
    assert_eq!(b.to_string(), "[::1]:8080");
    assert_eq!(a.port(), b.port());
    assert_ne!(a, b);
    assert!("localhost:8080".parse::<SocketAddr>().is_err());
    assert!("127.0.0.1:65536".parse::<SocketAddr>().is_err());
}
```

An `IpAddr` selects an IPv4 or IPv6 address. A `SocketAddr` adds a `u16` port. In endpoint text the brackets separate the IPv6 address from its port. Splitting on every colon would break `[::1]:8080`.

`parse::<SocketAddr>` checks numeric syntax locally. It does not resolve hostnames or open a connection. The trait `ToSocketAddrs` also accepts some hostname forms and may involve name resolution. A hostname can resolve to several addresses.

Two strings spelling the same IPv6 address can compare unequal as strings. Compare the parsed values first and use `Display` when converting them back to text. IPv4 and IPv6 loopback addresses remain distinct even when the ports match.

## Deduplicate numeric endpoints
id: endpoint_list
summary: Parse and deduplicate IPv4 and IPv6 socket addresses in input order.
difficulty: medium
minutes: 18
concepts: SocketAddr, HashSet, Result

Parse each entry with `SocketAddr::from_str`, without trimming. Keep the first occurrence of each distinct socket address in input order. Format each retained endpoint using its `Display` implementation. Return the zero-based index of the first invalid entry as `Err(index)`. No hostname lookup or network access is needed.

`["[::1]:8", "[0:0:0:0:0:0:0:1]:8", "[::1]:9"]` gives two strings, `"[::1]:8"` and `"[::1]:9"`. The grader displays a failed parse as a one-element list such as `["error 2"]`.

### Hints
- Use an explicitly typed SocketAddr binding so parse can infer its target.
- HashSet::insert returns true the first time. Store the formatted results in a separate vector.

### Starter
```rust
use std::net::SocketAddr;
use std::collections::HashSet;

fn solve(entries: &[String]) -> Result<Vec<String>, usize> {
    Ok(Vec::new())
}
```

### Solution
```rust
use std::net::SocketAddr;
use std::collections::HashSet;

fn solve(entries: &[String]) -> Result<Vec<String>, usize> {
    let mut seen = HashSet::new();
    let mut out = Vec::new();
    for (i, text) in entries.iter().enumerate() {
        let addr: SocketAddr = text.parse().map_err(|_| i)?;
        if seen.insert(addr) {
            out.push(addr.to_string());
        }
    }
    Ok(out)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(entries):
    import ipaddress
    out = []
    for i, text in enumerate(entries):
        try:
            host, port = text.rsplit(':', 1)
            ip = ipaddress.ip_address(host.strip('[]'))
            if (ip.version == 6) != (host.startswith('[') and host.endswith(']')):
                raise ValueError
            if not port.isdigit() or int(port) > 65535:
                raise ValueError
        except ValueError:
            return [f'error {i}']
        s = f'[{ip}]:{int(port)}' if ip.version == 6 else f'{ip}:{int(port)}'
        if s not in out:
            out.append(s)
    return out


def cases():
    return [{'entries': x} for x in [[], ["[::1]:8","[0:0:0:0:0:0:0:1]:8","[::1]:9"],
        ["127.0.0.1:1","127.0.0.1:0","127.0.0.1:1"], ["localhost:8080"], ["[::1]:65535","[::1]:65536"],
        ["127.0.0.1:8","[::1]:8","bad","x"], [" 127.0.0.1:1"], ["::1:4"], ["[2001:db8::2]:17"]]]


def build():
    return Problem(slug="endpoint_list", title="Deduplicate numeric endpoints", difficulty="medium",
                   summary="SocketAddr, HashSet, Result", params=['entries'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let entries: Vec<String> = gym_io::arg(args, 0);
        gym_io::timed(move || solve(&entries).unwrap_or_else(|i| vec![format!("error {i}")]))
    }));
}
```

### Editorial
The set records equality of typed endpoints. The vector separately preserves first-seen order. Formatting happens only for newly inserted values. Failure returns immediately, so later input cannot change the reported index.

```rust
use std::net::SocketAddr;
use std::collections::HashSet;

fn solve(entries: &[String]) -> Result<Vec<String>, usize> {
    let mut seen = HashSet::new();
    let mut out = Vec::new();
    for (i, text) in entries.iter().enumerate() {
        let addr: SocketAddr = text.parse().map_err(|_| i)?;
        if seen.insert(addr) {
            out.push(addr.to_string());
        }
    }
    Ok(out)
}
```

## Where does a message end?
id: stream_protocol
minutes: 13
summary: Define a length prefix and test the same message functions on an in-memory stream.
concepts: TcpStream, Read, Write, framing, BufWriter

```rust
use std::io::{self, Read, Write, ErrorKind};

fn send(mut w: impl Write, data: &[u8]) -> io::Result<()> {
    let n = u8::try_from(data.len())
        .map_err(|_| io::Error::new(ErrorKind::InvalidInput, "over 255 bytes"))?;
    w.write_all(&[n])?;
    w.write_all(data)?;
    w.flush()
}

fn receive(mut r: impl Read) -> io::Result<Vec<u8>> {
    let mut n = [0];
    r.read_exact(&mut n)?;
    let mut data = vec![0; usize::from(n[0])];
    r.read_exact(&mut data)?;
    Ok(data)
}

fn loopback() -> io::Result<()> {
    use std::net::{Ipv4Addr, TcpListener, TcpStream};

    let listener = TcpListener::bind((Ipv4Addr::LOCALHOST, 0))?;
    let mut client = TcpStream::connect(listener.local_addr()?)?;
    let (mut server, peer) = listener.accept()?;
    assert!(peer.ip().is_loopback());

    send(&mut client, b"ping")?;
    assert_eq!(receive(&mut server)?, b"ping");
    send(&mut server, b"pong")?;
    assert_eq!(receive(&mut client)?, b"pong");
    println!("ping -> pong");
    Ok(())
}

fn main() -> io::Result<()> {
    if std::env::args().nth(1).as_deref() == Some("--loopback") {
        return loopback();
    }
    let mut wire = Vec::new();
    send(&mut wire, b"hi")?;
    send(&mut wire, b"bye")?;
    assert_eq!(wire, b"\x02hi\x03bye");
    let mut r = wire.as_slice();
    assert_eq!(receive(&mut r)?, b"hi");
    assert_eq!(receive(&mut r)?, b"bye");
    assert!(r.is_empty());
    assert!(send(&mut wire, &[0; 256]).is_err());
    Ok(())
}
```

A TCP stream carries ordered bytes. Two writes can arrive together, and one write can require several reads. The first byte in this format specifies the number of bytes to read next. Compared with chapter 17 this format deliberately uses a smaller, one-byte length.

Run the program without arguments first. It uses a vector as the writer and a byte slice as the reader. Passing `&mut r` lets the first call advance the slice used by the second. Insert `wire[3] = 4;` just before `let mut r` and the last read fails with `UnexpectedEof`.

**Try a real connection.** Run `cargo run -- --loopback` in a new project or `cargo run --example stream_protocol -- --loopback` in the course package. It prints `ping -> pong`. Both ends run on your own machine. Port zero asks the operating system to choose an available port. `local_addr` gives the client the address with that port filled in.

`TcpListener::accept` yields a connected `TcpStream` and the peer's address. Each stream implements both `Read` and `Write`. The client sends first, the server reads and replies, then the client reads. With both ends in one thread, trying to receive before the matching send would block the very thread that must write the bytes.

`flush` pushes buffered output toward the underlying writer. It does not confirm that the receiving program processed the message. For a request and response, flushing a `BufWriter` before waiting for a reply can prevent both sides from waiting on one another.

A UDP socket exposes individual datagrams. Its receive buffer must be large enough for one datagram. A byte-stream framing rule and a datagram boundary solve different problems.

# 20 · Channels and atomic operations
Send results from several workers to one receiver, handle channel shutdown and count events across threads.

## Bounded channels and shutdown
id: rust_channels
minutes: 12
summary: A receiver can finish iterating after every sender has been dropped and all queued messages have been read.
concepts: mpsc, sync_channel, Send, thread::scope, drop

The parallel sums exercise in chapter 9 collected results by joining workers. What if the caller needs each result as soon as it arrives? A channel transfers ownership of a message from a sender to a receiver. `mpsc` means multiple producers, single consumer.

```rust
use std::{sync::mpsc, thread};

fn main() {
    let words = [String::from("São"), String::from("東京"), String::from("A")];
    let (tx, rx) = mpsc::sync_channel(1);
    let mut counts = [0; 3];

    thread::scope(|s| {
        for (i, word) in words.iter().enumerate() {
            let sender = tx.clone();
            s.spawn(move || {
                let len = word.chars().count();
                sender.send((i, len)).unwrap();
            });
        }
        drop(tx);
        for (i, n) in rx {
            counts[i] = n;
        }
    });
    assert_eq!(counts, [3, 2, 1]);
}
```

`move` takes a sender handle, the index and a borrowed `&String` into each closure. The scope guarantees the words live until all workers finish. Only the receiving thread writes to `counts`. Messages can arrive in any order, so each one carries its original position.

[`sync_channel(1)`](https://doc.rust-lang.org/std/sync/mpsc/fn.sync_channel.html) can hold one queued message. Another `send` waits for space if the queue is full. With capacity zero, sender and receiver meet for each transfer. The ordinary `channel()` has no fixed capacity, so a fast producer can get far ahead of a slow consumer.

**Trace two possible hangs.** Leaving `tx` alive keeps the loop waiting after the third message. Moving the loop outside the scope lets the queue fill while the scope waits for the blocked workers. Both problems follow from which operation waits for which other operation.

Here the receiver stays alive for every send. In a program where the consumer can quit early, handle `send` returning `Err` and stop producing work.

## Reassemble a batch from a channel
id: ordered_messages
summary: Reassemble indexed messages from a channel and detect duplicate or missing entries.
difficulty: medium
minutes: 23
concepts: Receiver, Option, Result, ownership

The receiver yields pairs of an index and an owned string. Collect exactly one string for each index in `0..n` and return the strings in index order. An empty string is a valid message.

Return `Err("range")` on the first out-of-range index or `Err("duplicate")` on the first repeated index, whichever arrives first. Continue checking even after all slots are filled. Only after the channel closes, return `Err("missing")` if any slot is empty.

For `n = 2`, messages `(1, "b"), (0, "")` give `Ok(["", "b"])`. One more message `(1, "c")` would make the batch invalid. The grader sends a finite batch and drops its sender.

### Hints
- Start with a Vec<Option<String>>. None marks an unfilled position.
- Use get_mut to check the index, then collect the options into Option<Vec<String>>.

### Starter
```rust
use std::sync::mpsc::Receiver;

fn solve(rx: Receiver<(usize, String)>, n: usize) -> Result<Vec<String>, &'static str> {
    todo!()
}
```

### Solution
```rust
use std::sync::mpsc::Receiver;

fn solve(rx: Receiver<(usize, String)>, n: usize) -> Result<Vec<String>, &'static str> {
    let mut slots = vec![None; n];
    for (i, text) in rx {
        let slot = slots.get_mut(i).ok_or("range")?;
        if slot.is_some() {
            return Err("duplicate");
        }
        *slot = Some(text);
    }
    slots.into_iter().collect::<Option<Vec<_>>>().ok_or("missing")
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(n, messages):
    slots = [None] * n
    for i, text in messages:
        if i >= n:
            return ['range']
        if slots[i] is not None:
            return ['duplicate']
        slots[i] = text
    return ['missing'] if None in slots else ['ok'] + slots


def cases():
    return [dict(zip(['n', 'messages'], row)) for row in [(0, []), (0, [(0,"x")]), (2, [(1,"b"),(0,"")]), (2, [(1,"b"),(0,""),(1,"c")]),
        (3, [(2,"z")]), (1, []), (1, [(0,""),(0,""),(1,"x")]), (4, [(3,"x"),(4,"y"),(3,"z")]),
        (3, [(2,"東京"),(0,"a"),(1,"b")]), (2, [(0,"a"),(1,"b"),(8,"x")])]]


def build():
    return Problem(slug="ordered_messages", title="Reassemble a batch from a channel", difficulty="medium",
                   summary="Receiver, Option, Result, ownership", params=['n', 'messages'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let n: usize = gym_io::arg(args, 0);
        let messages: Vec<(usize, String)> = gym_io::arg(args, 1);
        gym_io::timed(move || {
            let (tx, rx) = std::sync::mpsc::channel();
            for pair in messages { tx.send(pair).unwrap(); }
            drop(tx);
            match solve(rx, n) {
                Ok(mut values) => { values.insert(0, "ok".into()); values }
                Err(e) => vec![e.to_owned()],
            }
        })
    }));
}
```

### Editorial
The receiver owns every incoming string. Move each into its indexed slot and preserve the distinction between Some(empty string) and None. Collecting an iterator of options succeeds only if all positions are present. The final pass takes O(n) time and uses no string clones.

```rust
use std::sync::mpsc::Receiver;

fn solve(rx: Receiver<(usize, String)>, n: usize) -> Result<Vec<String>, &'static str> {
    let mut slots = vec![None; n];
    for (i, text) in rx {
        let slot = slots.get_mut(i).ok_or("range")?;
        if slot.is_some() {
            return Err("duplicate");
        }
        *slot = Some(text);
    }
    slots.into_iter().collect::<Option<Vec<_>>>().ok_or("missing")
}
```

## What does an atomic increment guarantee?
id: atomic_count
minutes: 11
summary: Use a single atomic read-modify-write operation when several threads update an independent counter.
concepts: AtomicUsize, Ordering, Relaxed, Sync, Mutex

Suppose each worker counts positive measurements. The caller needs only the total after the workers have finished. It can share a counter by reference because `AtomicUsize` implements `Sync`, the trait that permits sharing `&T` between threads.

```rust
use std::sync::atomic::{AtomicUsize, Ordering};
use std::thread;

fn main() {
    let values = [-1, 2, 0, 4, 7, 3, -8];
    let total = AtomicUsize::new(0);
    thread::scope(|s| {
        for chunk in values.chunks(3) {
            let counter = &total;
            s.spawn(move || {
                let local = chunk.iter().filter(|&&x| x > 0).count();
                counter.fetch_add(local, Ordering::Relaxed);
            });
        }
    });
    assert_eq!(total.load(Ordering::Relaxed), 4);
}
```

The three chunks contribute 1, 3 and 0. Each `fetch_add` reads the previous value and writes the sum as a single atomic operation. It returns the old value. Here we ignore that return value and do just one shared update per chunk.

Why not `load`, add locally, then `store`? Two workers could both read 0. One could write 1 and the other 3, losing the first contribution. Even the strongest memory ordering would still leave two separate operations.

[`Relaxed`](https://doc.rust-lang.org/std/sync/atomic/enum.Ordering.html) ensures atomic access to this counter. It gives no ordering guarantee for unrelated memory. The scope joins the workers before the final load. Reading the total inside the scope could give an intermediate count.

If the count and a list of matching positions must always agree, put both behind one `Mutex` and update them under the same guard. An atomic count alone cannot enforce that relationship.

# 21 · Futures and async Rust
Follow an async function through suspension and resumption, then implement and test a Future with the standard library.

## Calling an async function and polling its future
id: rust_await
minutes: 12
summary: Calling an async function builds a future. Its body starts when the future is polled.
concepts: async fn, await, Future, Pin, Context, Waker

`async fn double(n: u32) -> u32` describes the eventual output. The caller receives a type implementing `Future<Output = u32>`. Inside another async function, `.await` asks that future for its result. If the result is pending, the outer function suspends at that point.

```rust
use std::future::Future;
use std::sync::Arc;
use std::task::{Context, Poll, Wake, Waker};

struct Noop;
impl Wake for Noop {
    fn wake(self: Arc<Self>) {}
}

async fn double(n: u32) -> u32 {
    println!("doubling {n}");
    n * 2
}

fn main() {
    let mut task = Box::pin(async {
        let a = double(3).await;
        double(a).await
    });
    println!("created");
    let waker = Waker::from(Arc::new(Noop));
    let mut cx = Context::from_waker(&waker);
    assert_eq!(task.as_mut().poll(&mut cx), Poll::Ready(12));
}
```

The output is `created`, `doubling 3`, then `doubling 6`. Both inner futures finish immediately. There are two await expressions and zero suspensions. An await point permits suspension when the operation needs to wait.

`Future::poll` takes `self: Pin<&mut Self>` and `&mut Context<'_>`. A suspended function can hold references into its own state. `Box::pin` gives the future a stable location, and `as_mut()` lends a pinned mutable reference for one poll. The context supplies the waker a pending operation can use to tell its executor to poll again.

This one-poll test uses a waker that ignores notifications because both calculations finish immediately. It would lose wakeups from a pending future. Rust's standard library supplies the [`Future` interface](https://doc.rust-lang.org/std/future/trait.Future.html). An executor schedules tasks and polls them when they can make progress. Calling a blocking operation like `thread::sleep` inside `async` still blocks the thread polling it.

## Observe a suspension and a wakeup
id: rust_wake
minutes: 13
summary: Before returning Pending, arrange for the task to be woken when another poll can make progress.
concepts: Wake, Waker, Poll, Pin, Unpin, async

A future that yields once makes the scheduling contract visible. Its first poll records that it has yielded, requests another poll and returns `Pending`. On the next poll it can complete. The code after `.await` runs only then.

```rust
use std::future::Future;
use std::pin::Pin;
use std::sync::{Arc, atomic::{AtomicBool, Ordering}};
use std::task::{Context, Poll, Wake, Waker};

struct YieldOnce(bool);

impl Future for YieldOnce {
    type Output = u32;

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<u32> {
        if self.0 {
            return Poll::Ready(41);
        }
        self.0 = true;
        cx.waker().wake_by_ref();
        Poll::Pending
    }
}

struct Flag(AtomicBool);
impl Wake for Flag {
    fn wake(self: Arc<Self>) {
        self.0.store(true, Ordering::Relaxed);
    }
}

fn main() {
    let flag = Arc::new(Flag(AtomicBool::new(false)));
    let waker = Waker::from(Arc::clone(&flag));
    let mut cx = Context::from_waker(&waker);
    let mut task = Box::pin(async { YieldOnce(false).await + 1 });
    assert_eq!(task.as_mut().poll(&mut cx), Poll::Pending);
    assert!(flag.0.swap(false, Ordering::Relaxed));
    assert_eq!(task.as_mut().poll(&mut cx), Poll::Ready(42));
    assert!(!flag.0.load(Ordering::Relaxed));
}
```

`YieldOnce` holds only a boolean and automatically implements `Unpin`. That lets this implementation mutate its field through `Pin<&mut Self>`. The outer async block can keep the inner future between calls to `poll`.

Implementing [`Wake`](https://doc.rust-lang.org/std/task/trait.Wake.html) lets `Waker::from` turn an `Arc<Flag>` into a safe waker. The default `wake_by_ref` implementation clones the handle and calls `wake`. The flag records a request to run again. The test itself performs the second poll. Once a future returns `Ready`, the caller must stop polling it.

A real socket waiting for bytes would register the current waker with an event source. Waking itself repeatedly before bytes arrive would waste CPU. Here the state change makes another poll useful immediately.

## Implement a future that yields n times
id: countdown_poll
summary: Implement a future and check each wakeup as it counts down to completion.
difficulty: medium
minutes: 22
concepts: Future, Pin, Waker, Poll

Implement `Future<Output = ()>` for `Countdown`. If `remaining` is positive, decrement it, wake the current task exactly once and return `Pending`. When a poll starts with zero remaining, return `Ready(())` without waking. Each call must return immediately.

For an initial count of 2 the grader expects three polls. The first two leave counts of 1 and 0 with one wake each. The last returns ready with zero wakes. The grader supplies a new waker for each poll and stops at completion or after `n + 1` polls.

### Hints
- Branch on zero before subtracting. The last decrement still yields Pending.
- Use cx.waker().wake_by_ref() to request another poll through the borrowed waker.

### Starter
```rust
use std::future::Future;
use std::pin::Pin;
use std::task::{Context, Poll};

struct Countdown { remaining: u32 }

impl Future for Countdown {
    type Output = ();

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<()> {
        todo!()
    }
}
```

### Solution
```rust
use std::future::Future;
use std::pin::Pin;
use std::task::{Context, Poll};

struct Countdown { remaining: u32 }

impl Future for Countdown {
    type Output = ();

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<()> {
        if self.remaining == 0 {
            return Poll::Ready(());
        }
        self.remaining -= 1;
        cx.waker().wake_by_ref();
        Poll::Pending
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(n):
    return [[False, i, 1] for i in reversed(range(n))] + [[True, 0, 0]]


def cases():
    return [{'n': x} for x in [0, 1, 2, 5, 17, 32]]


def build():
    return Problem(slug="countdown_poll", title="Implement a future that yields n times", difficulty="medium",
                   summary="Future, Pin, Waker, Poll", params=['n'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let n: u32 = gym_io::arg(args, 0);
        gym_io::timed(move || {
            use std::sync::{Arc, atomic::{AtomicUsize, Ordering}};
            use std::task::{Wake, Waker};
            struct Count(AtomicUsize);
            impl Wake for Count {
                fn wake(self: Arc<Self>) {
                    self.0.fetch_add(1, Ordering::Relaxed);
                }
            }
            let mut task = Box::pin(Countdown { remaining: n });
            let mut trace = Vec::new();
            for _ in 0..=n {
                let hits = Arc::new(Count(AtomicUsize::new(0)));
                let waker = Waker::from(Arc::clone(&hits));
                let mut cx = Context::from_waker(&waker);
                let ready = task.as_mut().poll(&mut cx).is_ready();
                trace.push((ready, task.remaining, hits.0.load(Ordering::Relaxed)));
                if ready { break; }
            }
            trace
        })
    }));
}
```

### Editorial
Each pending poll spends one unit and schedules the next poll. Checking zero at entry keeps the final pending poll separate from the ready poll. The test records readiness, the remaining count and notifications sent to the current waker.

```rust
use std::future::Future;
use std::pin::Pin;
use std::task::{Context, Poll};

struct Countdown { remaining: u32 }

impl Future for Countdown {
    type Output = ();

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<()> {
        if self.remaining == 0 {
            return Poll::Ready(());
        }
        self.remaining -= 1;
        cx.waker().wake_by_ref();
        Poll::Pending
    }
}
```

# 22 · A line search tool
Build a command-line search program with numbered matches, bounded output buffering and tests for read and write failures.

## Read lines without losing significant whitespace
id: line_endings
minutes: 10
summary: Remove only the line terminator so a search can distinguish spaces, blank lines and an unterminated last line.
concepts: BufRead, read_line, strip_suffix, UTF-8, Write

Chapter 10 counted bytes, including line endings. For a search tool, the ending should stay out of the match and the printed line. A file can contain both LF and CRLF. A lone carriage return at the end of a file is data.

```rust
use std::io::{self, BufRead, Write};

fn content(raw: &str) -> &str {
    match raw.strip_suffix('\n') {
        Some(s) => s.strip_suffix('\r').unwrap_or(s),
        None => raw,
    }
}

fn main() -> io::Result<()> {
    let mut input = "  red \r\n\ncafé\r".as_bytes();
    let mut buf = String::new();
    let mut out = Vec::new();
    let mut number = 0;
    loop {
        buf.clear();
        if input.read_line(&mut buf)? == 0 { break; }
        number += 1;
        writeln!(out, "{number}:{}", content(&buf))?;
    }
    assert_eq!(out, "1:  red \n2:\n3:café\r\n".as_bytes());
    Ok(())
}
```

`read_line` appends to its string and returns the number of bytes read. A blank LF line reads one byte. EOF reads zero. `clear` resets the length and retains capacity for the next read. The slice from `content` lives only until the write finishes, so the next iteration can modify the buffer.

`trim_end` would discard the space after `red`. Stripping a carriage return unconditionally would change the third line. Removing a CR only when it precedes an LF preserves both cases. The output always adds one LF per printed record.

`writeln!` accepts a writer and format arguments. A `Vec<u8>` implements `Write`, so the assertion checks the exact output bytes with no temporary file. The same code can write to a locked standard output handle.

## Search a UTF-8 stream and number the matches
id: stream_search
summary: Search a UTF-8 stream, print numbered matching lines and propagate read and write errors.
difficulty: hard
minutes: 30
concepts: BufRead, Write, Result, str, testing

Implement `search` for a buffered reader and a writer. For each line that contains `needle` as a case-sensitive literal substring, write the original one-based line number, a colon, the line content and one LF. Return the number of matching lines. Print each matching line once even if the pattern occurs twice.

Remove LF and CRLF terminators before matching. Keep all other whitespace. Include a final unterminated line. An empty needle matches every line. Empty input has zero lines. For `"tea\ncafé\r\ntea tea"` with `"tea"` write `"1:tea\n3:tea tea\n"` and return `Ok(2)`.

Use one reusable line buffer. Propagate the first reader or writer error with `?`. Leave flushing to the caller. The grader passes invalid UTF-8 and a writer with limited capacity as well as ordinary text. It shows either the count and captured output or the I/O error kind.

### Hints
- Increment the line number after every successful nonempty read. Increment the match count only after a successful write.
- Use str::contains on the line content. Borrow the buffer for the match and the write before clearing it again.

### Starter
```rust
use std::io::{self, BufRead, Write};

fn search<R: BufRead, W: Write>(
    mut input: R, mut out: W, needle: &str,
) -> io::Result<usize> {
    todo!()
}
```

### Solution
```rust
use std::io::{self, BufRead, Write};

fn search<R: BufRead, W: Write>(
    mut input: R, mut out: W, needle: &str,
) -> io::Result<usize> {
    let mut buf = String::new();
    let (mut number, mut hits) = (0usize, 0usize);
    loop {
        buf.clear();
        if input.read_line(&mut buf)? == 0 { break; }
        number += 1;
        let line = match buf.strip_suffix('\n') {
            Some(s) => s.strip_suffix('\r').unwrap_or(s),
            None => &buf,
        };
        if line.contains(needle) {
            writeln!(out, "{number}:{line}")?;
            hits += 1;
        }
    }
    Ok(hits)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(data, needle, limit):
    out = b''
    hits = 0
    data = bytes(data)
    i = 0
    while data:
        raw, sep, data = data.partition(b'\n')
        if sep and raw.endswith(b'\r'):
            raw = raw[:-1]
        i += 1
        try:
            line = raw.decode()
        except UnicodeDecodeError:
            return ['InvalidData']
        if needle in line:
            hits += 1
            out += f'{i}:{line}\n'.encode()
            if len(out) > limit:
                return ['WriteZero']
    return [str(hits), out.decode()]


def cases():
    return [dict(zip(['data', 'needle', 'limit'], row)) for row in [([], "", 0), ([255], "", 64), (list(b"a\n\xff"),"a",0),
        (list(b"a\n\xff"),"a",8), (list(b"a\n"),"a",3), (list(b"a\n"),"a",4),
        (list("tea\ncafé\r\ntea tea".encode()),"tea",90),
        (list("café\nCafé\ncafe".encode()),"fé",60), (list(b"\n\n"),"",90),
        (list(b"x\r\n\t \ny\r"),"",90), (list(b"abc\r\n"),"\r",90),
        (list(b"abc\n"),"\n",90), (list(b"ABC\n"),"a",0), (list(b"\n"*11+b"x"),"x",90)]]


def build():
    return Problem(slug="stream_search", title="Search a UTF-8 stream and number the matches", difficulty="hard",
                   summary="BufRead, Write, Result, str, testing", params=['data', 'needle', 'limit'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let data: Vec<u8> = gym_io::arg(args, 0);
        let needle: String = gym_io::arg(args, 1);
        let limit: usize = gym_io::arg(args, 2);
        gym_io::timed(move || {
            let mut out = vec![0u8; limit];
            let mut sink = out.as_mut_slice();
            match search(data.as_slice(), &mut sink, &needle) {
                Ok(n) => {
                    let written = limit - sink.len();
                    vec![n.to_string(), String::from_utf8_lossy(&out[..written]).into_owned()]
                }
                Err(e) => vec![format!("{:?}", e.kind())],
            }
        })
    }));
}
```

### Editorial
A read advances the source line number even if the match fails. A successful write advances the hit count. The search holds one line at a time, so its own buffer scales with the longest line. If an error occurs, earlier bytes may already have reached the writer. Returning Err cannot undo those writes.

```rust
use std::io::{self, BufRead, Write};

fn search<R: BufRead, W: Write>(
    mut input: R, mut out: W, needle: &str,
) -> io::Result<usize> {
    let mut buf = String::new();
    let (mut number, mut hits) = (0usize, 0usize);
    loop {
        buf.clear();
        if input.read_line(&mut buf)? == 0 { break; }
        number += 1;
        let line = match buf.strip_suffix('\n') {
            Some(s) => s.strip_suffix('\r').unwrap_or(s),
            None => &buf,
        };
        if line.contains(needle) {
            writeln!(out, "{number}:{line}")?;
            hits += 1;
        }
    }
    Ok(hits)
}
```

## Wire the search function to files, stdin and stdout
id: search_cli
minutes: 15
summary: Keep operating-system arguments and buffered output in main so the search function can be tested with ordinary byte slices.
concepts: args_os, OsString, BufWriter, flush, tests, CLI

Put this program in `src/main.rs`. The middle function is the solution from the preceding exercise. Substitute your implementation to test it as part of a complete program. The first argument is a UTF-8 pattern, the second an optional file path. With no arguments the program prints all standard input lines with numbers.

```rust
use std::env;
use std::fs::File;
use std::io::{BufReader, BufWriter, ErrorKind};

use std::io::{self, BufRead, Write};

fn search<R: BufRead, W: Write>(
    mut input: R, mut out: W, needle: &str,
) -> io::Result<usize> {
    let mut buf = String::new();
    let (mut number, mut hits) = (0usize, 0usize);
    loop {
        buf.clear();
        if input.read_line(&mut buf)? == 0 { break; }
        number += 1;
        let line = match buf.strip_suffix('\n') {
            Some(s) => s.strip_suffix('\r').unwrap_or(s),
            None => &buf,
        };
        if line.contains(needle) {
            writeln!(out, "{number}:{line}")?;
            hits += 1;
        }
    }
    Ok(hits)
}

fn main() -> io::Result<()> {
    let mut args = env::args_os().skip(1);
    let needle = args.next().unwrap_or_default().into_string()
        .map_err(|_| io::Error::new(ErrorKind::InvalidInput, "pattern must be UTF-8"))?;
    let path = args.next();
    if args.next().is_some() {
        return Err(io::Error::new(ErrorKind::InvalidInput, "expected [pattern] [path]"));
    }

    let mut out = BufWriter::new(io::stdout().lock());
    match path {
        Some(p) => search(BufReader::new(File::open(p)?), &mut out, &needle)?,
        None => search(io::stdin().lock(), &mut out, &needle)?,
    };
    out.flush()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn preserves_source_positions() {
        let mut out = Vec::new();
        let n = search("a\ncafé\r\nb\ncafé".as_bytes(), &mut out, "fé").unwrap();
        assert_eq!(n, 2);
        assert_eq!(out, "2:café\n4:café\n".as_bytes());
    }

    #[test]
    fn detects_a_full_writer() {
        let mut storage = [0u8; 3];
        let error = search(&b"x"[..], &mut storage[..], "x").unwrap_err();
        assert_eq!(error.kind(), ErrorKind::WriteZero);
    }
}
```

The pattern must become a `String` for `str::contains`. The path stays an `OsString` all the way to `File::open`. Each arm of `match` instantiates `search` with a different reader type. Both calls return a `usize` after `?`, and the semicolon after `match` discards that count. Only matching lines go to stdout.

The function borrows `&mut out`. Passing the writer by value would move it, leaving `main` unable to call `flush`. A buffered write can succeed before the underlying device sees the bytes. An explicit final flush makes a delayed error visible to the caller.

Run the tests and both input modes from a POSIX shell. In the downloadable Cargo package add `--example search_cli` immediately after `cargo test` or `cargo run`.

```sh
cargo test
printf 'tea\ncafé\r\ntea tea' | cargo run --quiet -- tea
printf 'tea\ncafé\r\ntea tea' > drinks.txt
cargo run --quiet -- tea drinks.txt
```

Both searches print `1:tea` and `3:tea tea` on separate lines. The second test offers three bytes of space for the four bytes in `"1:x\n"`. The writer accepts a prefix, then runs out of space. This is why testing only with a growing vector could miss a dropped write error.

To extend the program, add a `-v` flag that prints nonmatching lines. Keep argument parsing in `main` and pass a boolean to `search`. Before changing the loop, write a test for the inverted empty pattern. The expected output is empty because every line contains the empty string.

# 23 · Data structures built on indices
Store linked nodes in a vector and refer to them by position. Build a cache, a router and a memory allocator.

## Link nodes with indices
id: arena_links
minutes: 12
summary: Keep nodes in one Vec and link them by index, so a doubly linked list needs no Rc or unsafe code.
concepts: arena, Vec, indices, linked list, free list

A doubly linked list has two links to each node, so neither neighbor can own it. `Rc<RefCell<Node>>` with `Weak` back links works but adds reference counts and runtime borrow checks. A simpler design gives one `Vec` ownership of every node and stores positions as links.

```rust
const NONE: usize = usize::MAX;

struct Node { name: String, prev: usize, next: usize }

struct Queue { nodes: Vec<Node>, first: usize, last: usize }

impl Queue {
    fn new() -> Self {
        Self { nodes: Vec::new(), first: NONE, last: NONE }
    }

    fn unlink(&mut self, i: usize) {
        let (prev, next) = (self.nodes[i].prev, self.nodes[i].next);
        if prev == NONE { self.first = next } else { self.nodes[prev].next = next }
        if next == NONE { self.last = prev } else { self.nodes[next].prev = prev }
    }

    fn link_last(&mut self, i: usize) {
        self.nodes[i].prev = self.last;
        self.nodes[i].next = NONE;
        if self.last == NONE { self.first = i } else { self.nodes[self.last].next = i }
        self.last = i;
    }

    fn add(&mut self, name: &str) -> usize {
        self.nodes.push(Node { name: name.into(), prev: NONE, next: NONE });
        self.link_last(self.nodes.len() - 1);
        self.nodes.len() - 1
    }

    fn names(&self) -> Vec<&str> {
        let mut out = Vec::new();
        let mut i = self.first;
        while i != NONE {
            out.push(self.nodes[i].name.as_str());
            i = self.nodes[i].next;
        }
        out
    }
}

fn main() {
    let mut q = Queue::new();
    let a = q.add("a");
    let b = q.add("b");
    q.add("c");
    q.unlink(b);
    q.link_last(b);
    assert_eq!(q.names(), ["a", "c", "b"]);
    q.unlink(a);
    assert_eq!(q.names(), ["c", "b"]);
    assert_eq!(q.nodes[a].name, "a");
}
```

Moving `b` to the end changes a few integers. The strings stay where they are and no other node moves. Copying `prev` and `next` into locals first ends the shared borrow before the writes begin.

The compiler no longer checks these links. After `unlink(a)` the index `a` still names a slot in the vector. If you reuse that slot for another node, every old copy of the index silently refers to the new one. Structures that hand indices to callers often store a generation number beside each one to detect this.

To reuse removed slots, keep their indices in a second `Vec<usize>` and pop from it before pushing a new node.

## Build an LRU cache with a byte budget
id: lru_bytes
summary: Build a least-recently-used cache limited by total bytes, with constant-time lookups and evictions.
difficulty: hard
minutes: 40
concepts: arena, HashMap, LRU, eviction, borrowing

Implement `Cache`. An entry costs `key.len() + value.len()` bytes, and the total cost of the entries never exceeds `budget`.

- `get` returns the value and makes the entry the most recently used.
- `put` inserts or replaces an entry and makes it the most recently used. It then evicts the least recently used entries until the cache fits, and returns the evicted keys in eviction order.
- If the new entry alone costs more than the budget, `put` stores nothing, removes any older value for that key and returns an empty list.
- `used` returns the current cost in bytes.

With a budget of 6, `put("a", "11")` and `put("b", "22")` fill the cache. After `get("a")`, `put("c", "3")` evicts `["b"]` and leaves 5 bytes used.

The grader replays short sequences, then a cache holding 200,000 entries. Scanning the entries on each `get` is too slow.

### Hints
- Map each key to a slot index. Keep the recency order in prev and next fields, as in the lesson.
- A replacement changes the cost by the difference between two values. Remove the old entry first and the arithmetic becomes simple.
- Reuse freed slots. Otherwise a small cache that runs for a long time grows without limit.

### Starter
```rust
struct Cache {
    budget: usize,
}

impl Cache {
    fn new(budget: usize) -> Self {
        Self { budget }
    }

    fn get(&mut self, key: &str) -> Option<&str> {
        None
    }

    fn put(&mut self, key: String, value: String) -> Vec<String> {
        Vec::new()
    }

    fn used(&self) -> usize {
        0
    }
}
```

### Solution
```rust
use std::collections::HashMap;

const NONE: usize = usize::MAX;

struct Node { key: String, value: String, prev: usize, next: usize }

struct Cache {
    budget: usize,
    used: usize,
    slots: HashMap<String, usize>,
    nodes: Vec<Node>,
    free: Vec<usize>,
    oldest: usize,
    newest: usize,
}

impl Cache {
    fn new(budget: usize) -> Self {
        Self {
            budget, used: 0, slots: HashMap::new(), nodes: Vec::new(),
            free: Vec::new(), oldest: NONE, newest: NONE,
        }
    }

    fn unlink(&mut self, i: usize) {
        let (prev, next) = (self.nodes[i].prev, self.nodes[i].next);
        if prev == NONE { self.oldest = next } else { self.nodes[prev].next = next }
        if next == NONE { self.newest = prev } else { self.nodes[next].prev = prev }
    }

    fn link_newest(&mut self, i: usize) {
        self.nodes[i].prev = self.newest;
        self.nodes[i].next = NONE;
        if self.newest == NONE { self.oldest = i } else { self.nodes[self.newest].next = i }
        self.newest = i;
    }

    fn remove(&mut self, i: usize) -> String {
        self.unlink(i);
        let key = std::mem::take(&mut self.nodes[i].key);
        let value = std::mem::take(&mut self.nodes[i].value);
        self.used -= key.len() + value.len();
        self.slots.remove(&key);
        self.free.push(i);
        key
    }

    fn get(&mut self, key: &str) -> Option<&str> {
        let i = *self.slots.get(key)?;
        self.unlink(i);
        self.link_newest(i);
        Some(&self.nodes[i].value)
    }

    fn put(&mut self, key: String, value: String) -> Vec<String> {
        if let Some(&i) = self.slots.get(&key) {
            self.remove(i);
        }
        let cost = key.len() + value.len();
        if cost > self.budget {
            return Vec::new();
        }
        let mut evicted = Vec::new();
        while self.used + cost > self.budget {
            evicted.push(self.remove(self.oldest));
        }
        self.used += cost;
        let node = Node { key: key.clone(), value, prev: NONE, next: NONE };
        let i = match self.free.pop() {
            Some(i) => { self.nodes[i] = node; i }
            None => { self.nodes.push(node); self.nodes.len() - 1 }
        };
        self.slots.insert(key, i);
        self.link_newest(i);
        evicted
    }

    fn used(&self) -> usize {
        self.used
    }
}
```

### Files
```python file=problem.py
from collections import OrderedDict

from gymkit.spec import Problem


class Model:
    def __init__(self, budget):
        self.budget, self.used, self.items = budget, 0, OrderedDict()

    def drop(self, key):
        self.used -= len(key.encode()) + len(self.items.pop(key).encode())

    def get(self, key):
        if key not in self.items:
            return None
        self.items.move_to_end(key)
        return self.items[key]

    def put(self, key, value):
        if key in self.items:
            self.drop(key)
        cost = len(key.encode()) + len(value.encode())
        if cost > self.budget:
            return []
        out = []
        while self.used + cost > self.budget:
            old = next(iter(self.items))
            self.drop(old)
            out.append(old)
        self.items[key] = value
        self.used += cost
        return out


def reference(budget, ops, entries):
    cache = Model(budget)
    if entries:
        n, total = entries, 0
        for i in range(n):
            cache.put(f"{i:07}", "v")
        for i in range(n):
            total += cache.get(f"{i * 7919 % n:07}") is not None
        for i in range(n // 2):
            for key in cache.put(f"{n + i:07}", "v"):
                total = (total * 31 + int(key)) % 1_000_000_007
        return [str(total), str(cache.used)]
    out = []
    for op in ops:
        if op[0] == "get":
            value = cache.get(op[1])
            out.append("none" if value is None else "value " + value)
        else:
            out.append("evicted " + ",".join(cache.put(op[1], op[2])) + f" used {cache.used}")
    return out


def cases():
    def put(k, v): return ["put", k, v]
    def get(k): return ["get", k, ""]
    rows = [
        (6, [put("a", "11"), put("b", "22"), get("a"), put("c", "3"), get("b"), get("a"), get("c")]),
        (4, [get("x"), put("x", ""), put("y", ""), put("z", "123"), get("x"), get("y"), get("z")]),
        (6, [put("a", "1"), put("b", "2"), put("a", "1234"), get("b"), put("a", "9"), put("c", "7"), put("d", "8")]),
        (5, [put("a", "1"), put("b", "2"), put("a", "12345"), get("a"), get("b"), put("c", "12345"), get("b")]),
        (0, [put("", ""), get(""), put("a", ""), get("a")]),
        (7, [put("é", "1"), put("東", "2"), get("é"), put("z", "3"), get("東")]),
        (3, [put(str(i % 5), "x") for i in range(12)] + [get(str(i)) for i in range(5)]),
        (9, [op for i in range(40) for op in (put("abcdef"[i * i % 6], "x" * (i % 4)), get("abcdef"[i * 5 % 6]))]),
    ]
    return ([{"budget": b, "ops": ops, "entries": 0} for b, ops in rows]
            + [{"budget": 200_000 * 8, "ops": [], "entries": 200_000, "_name": "200,000 live entries"}])


def build():
    return Problem(slug="lru_bytes", title="Build an LRU cache with a byte budget", difficulty="hard",
                   summary="arena, HashMap, LRU, eviction, borrowing", params=['budget', 'ops', 'entries'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

/// Run `work` on its own thread and fail the case if it takes longer than `seconds`.
/// After one case ran out of time the others get 2 seconds, so the learner sees every result.
fn guarded<T: Send + 'static>(seconds: u64, late: &str, work: impl FnOnce() -> T + Send + 'static) -> T {
    static LATE: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
    let seconds = if LATE.load(std::sync::atomic::Ordering::SeqCst) { 2 } else { seconds };
    let (tx, rx) = std::sync::mpsc::channel();
    std::thread::spawn(move || {
        let _ = tx.send(std::panic::catch_unwind(std::panic::AssertUnwindSafe(work)));
    });
    match rx.recv_timeout(std::time::Duration::from_secs(seconds)) {
        Ok(Ok(value)) => value,
        Ok(Err(cause)) => match (cause.downcast_ref::<String>(), cause.downcast_ref::<&str>()) {
            (Some(text), _) => panic!("{text}"),
            (_, Some(text)) => panic!("{text}"),
            _ => panic!("the solution panicked"),
        },
        Err(_) => {
            LATE.store(true, std::sync::atomic::Ordering::SeqCst);
            panic!("{late}")
        }
    }
}
fn main() {
    std::process::exit(gym_io::serve(|args| {
        let budget: usize = gym_io::arg(args, 0);
        let ops: Vec<(String, String, String)> = gym_io::arg(args, 1);
        let n: usize = gym_io::arg(args, 2);
        gym_io::timed(move || guarded(10, "too slow: get and put must not scan the entries", move || {
            let mut cache = Cache::new(budget);
            if n > 0 {
                let mut total = 0usize;
                for i in 0..n { cache.put(format!("{i:07}"), "v".into()); }
                for i in 0..n { total += cache.get(&format!("{:07}", i * 7919 % n)).is_some() as usize; }
                for i in 0..n / 2 {
                    for key in cache.put(format!("{:07}", n + i), "v".into()) {
                        total = (total * 31 + key.parse::<usize>().unwrap()) % 1_000_000_007;
                    }
                }
                return vec![total.to_string(), cache.used().to_string()];
            }
            ops.into_iter().map(|(op, key, value)| {
                if op == "get" {
                    cache.get(&key).map_or("none".into(), |v| format!("value {v}"))
                } else {
                    let evicted = cache.put(key, value).join(",");
                    format!("evicted {evicted} used {}", cache.used())
                }
            }).collect()
        }))
    }));
}
```

### Editorial
The map finds a slot, and the links give its place in the recency order. Each operation touches a constant number of slots, plus one step per evicted entry. Every entry is evicted at most once, so a sequence of n calls takes O(n) time.

`remove` handles replacement and eviction, which leaves one place where `used` decreases. Evicting before the insertion means the new entry can never evict itself.

`get` takes `&mut self` because it changes the order. The returned `&str` keeps that mutable borrow alive, so a caller cannot hold a value from the cache while inserting another one. `Option<Arc<str>>` would lift that restriction for the price of a reference count.

```rust
use std::collections::HashMap;

const NONE: usize = usize::MAX;

struct Node { key: String, value: String, prev: usize, next: usize }

struct Cache {
    budget: usize,
    used: usize,
    slots: HashMap<String, usize>,
    nodes: Vec<Node>,
    free: Vec<usize>,
    oldest: usize,
    newest: usize,
}

impl Cache {
    fn new(budget: usize) -> Self {
        Self {
            budget, used: 0, slots: HashMap::new(), nodes: Vec::new(),
            free: Vec::new(), oldest: NONE, newest: NONE,
        }
    }

    fn unlink(&mut self, i: usize) {
        let (prev, next) = (self.nodes[i].prev, self.nodes[i].next);
        if prev == NONE { self.oldest = next } else { self.nodes[prev].next = next }
        if next == NONE { self.newest = prev } else { self.nodes[next].prev = prev }
    }

    fn link_newest(&mut self, i: usize) {
        self.nodes[i].prev = self.newest;
        self.nodes[i].next = NONE;
        if self.newest == NONE { self.oldest = i } else { self.nodes[self.newest].next = i }
        self.newest = i;
    }

    fn remove(&mut self, i: usize) -> String {
        self.unlink(i);
        let key = std::mem::take(&mut self.nodes[i].key);
        let value = std::mem::take(&mut self.nodes[i].value);
        self.used -= key.len() + value.len();
        self.slots.remove(&key);
        self.free.push(i);
        key
    }

    fn get(&mut self, key: &str) -> Option<&str> {
        let i = *self.slots.get(key)?;
        self.unlink(i);
        self.link_newest(i);
        Some(&self.nodes[i].value)
    }

    fn put(&mut self, key: String, value: String) -> Vec<String> {
        if let Some(&i) = self.slots.get(&key) {
            self.remove(i);
        }
        let cost = key.len() + value.len();
        if cost > self.budget {
            return Vec::new();
        }
        let mut evicted = Vec::new();
        while self.used + cost > self.budget {
            evicted.push(self.remove(self.oldest));
        }
        self.used += cost;
        let node = Node { key: key.clone(), value, prev: NONE, next: NONE };
        let i = match self.free.pop() {
            Some(i) => { self.nodes[i] = node; i }
            None => { self.nodes.push(node); self.nodes.len() - 1 }
        };
        self.slots.insert(key, i);
        self.link_newest(i);
        evicted
    }

    fn used(&self) -> usize {
        self.used
    }
}
```

## Walk a tree of path segments
id: segment_tree
minutes: 10
summary: Store a tree in a Vec and follow one edge per path segment instead of comparing whole strings.
concepts: tries, HashMap entry, arena, recursion

```rust
use std::collections::HashMap;

#[derive(Default)]
struct Node { children: HashMap<String, usize>, files: usize }

struct Tree { nodes: Vec<Node> }

impl Tree {
    fn add(&mut self, path: &str) {
        let mut at = 0;
        self.nodes[at].files += 1;
        for part in path.split('/') {
            at = match self.nodes[at].children.get(part) {
                Some(&next) => next,
                None => {
                    self.nodes.push(Node::default());
                    let next = self.nodes.len() - 1;
                    self.nodes[at].children.insert(part.to_owned(), next);
                    next
                }
            };
            self.nodes[at].files += 1;
        }
    }

    fn count(&self, folder: &str) -> usize {
        folder.split('/')
            .try_fold(0, |at, part| self.nodes[at].children.get(part).copied())
            .map_or(0, |at| self.nodes[at].files)
    }
}

fn main() {
    let mut tree = Tree { nodes: vec![Node::default()] };
    for path in ["src/main.rs", "src/net/tcp.rs", "src/net/udp.rs", "srv/x"] {
        tree.add(path);
    }
    assert_eq!(tree.count("src"), 3);
    assert_eq!(tree.count("src/net"), 2);
    assert_eq!(tree.count("sr"), 0);
    assert_eq!(tree.nodes.len(), 8);
}
```

Paths that share a prefix share its nodes. `count("src/net")` does two map lookups however many files the tree holds. The query `"sr"` finds nothing because an edge matches a whole segment.

`add` looks up `part` and copies the index out before it changes `self.nodes`. The tempting `entry(part.to_owned()).or_insert_with(|| self.nodes.push(...))` borrows `self.nodes` twice and fails with E0500. It would also allocate a string for segments that already exist.

`try_fold` over options stops at the first missing edge. A search with several candidate edges at one node needs recursion instead: try the preferred edge, and if its subtree has no match, return and try the next one.

## Match HTTP routes with parameters
id: route_match
summary: Build a router that prefers literal segments, captures parameters and backtracks out of dead ends.
difficulty: hard
minutes: 40
concepts: tries, backtracking, HashMap, Option, recursion

Implement `Router`. A pattern starts with `/` and has three kinds of segment.

| Segment | Matches |
|---|---|
| `users` | Exactly that text |
| `:id` | One nonempty segment, captured as `id` |
| `*rest` | Everything that remains, slashes included, if it is nonempty. Always the last segment. |

`find` returns the id of the best route and its captures from left to right. Compare candidates segment by segment from the left. A literal beats a parameter, and a parameter beats a catch-all. A choice that leads to a dead end must be undone.

`add` returns `Err("conflict")` and changes nothing if an existing route matches exactly the same paths, such as `/users/:id` and `/users/:name`. Two routes may name the same position differently, as in `/users/:id` and `/users/:name/posts`. Each reports its own names.

With routes `/users/me/edit` and `/users/:id/posts`, the path `/users/me/posts` matches the second route with `id = me`. A trailing slash is significant because it adds an empty segment, which only an empty literal matches. Paths have at most 16 segments.

The grader also performs 50,000 lookups in a table of 50,000 routes.

### Hints
- Give each node a map of literal children, one optional parameter child and one optional catch-all route.
- Parameter names belong to the route. Store them with its id at the end of the pattern and keep only the matched values during the search.
- Write a recursive function that returns Option. After a failed parameter branch, pop the value it pushed.

### Starter
```rust
struct Router {}

impl Router {
    fn new() -> Self {
        Self {}
    }

    fn add(&mut self, pattern: &str, id: u32) -> Result<(), &'static str> {
        Ok(())
    }

    fn find(&self, path: &str) -> Option<(u32, Vec<(String, String)>)> {
        None
    }
}
```

### Solution
```rust
use std::collections::HashMap;

struct Route { id: u32, names: Vec<String> }

#[derive(Default)]
struct Node {
    literal: HashMap<String, usize>,
    param: Option<usize>,
    rest: Option<Route>,
    end: Option<Route>,
}

struct Router { nodes: Vec<Node> }

impl Router {
    fn new() -> Self {
        Self { nodes: vec![Node::default()] }
    }

    fn push(&mut self) -> usize {
        self.nodes.push(Node::default());
        self.nodes.len() - 1
    }

    fn add(&mut self, pattern: &str, id: u32) -> Result<(), &'static str> {
        let mut at = 0;
        let mut names = Vec::new();
        for part in pattern[1..].split('/') {
            if let Some(name) = part.strip_prefix('*') {
                names.push(name.to_owned());
                return Self::set(&mut self.nodes[at].rest, Route { id, names });
            }
            at = if let Some(name) = part.strip_prefix(':') {
                names.push(name.to_owned());
                match self.nodes[at].param {
                    Some(next) => next,
                    None => {
                        let next = self.push();
                        self.nodes[at].param = Some(next);
                        next
                    }
                }
            } else {
                match self.nodes[at].literal.get(part) {
                    Some(&next) => next,
                    None => {
                        let next = self.push();
                        self.nodes[at].literal.insert(part.to_owned(), next);
                        next
                    }
                }
            };
        }
        Self::set(&mut self.nodes[at].end, Route { id, names })
    }

    fn set(slot: &mut Option<Route>, route: Route) -> Result<(), &'static str> {
        if slot.is_some() {
            return Err("conflict");
        }
        *slot = Some(route);
        Ok(())
    }

    fn walk<'r, 'p>(
        &'r self, at: usize, path: Option<&'p str>, values: &mut Vec<&'p str>,
    ) -> Option<&'r Route> {
        let node = &self.nodes[at];
        let path = match path {
            Some(path) => path,
            None => return node.end.as_ref(),
        };
        let (part, tail) = match path.split_once('/') {
            Some((part, tail)) => (part, Some(tail)),
            None => (path, None),
        };
        if let Some(&next) = node.literal.get(part) {
            if let Some(route) = self.walk(next, tail, values) {
                return Some(route);
            }
        }
        if let (Some(next), false) = (node.param, part.is_empty()) {
            values.push(part);
            if let Some(route) = self.walk(next, tail, values) {
                return Some(route);
            }
            values.pop();
        }
        if let (Some(route), false) = (&node.rest, path.is_empty()) {
            values.push(path);
            return Some(route);
        }
        None
    }

    fn find(&self, path: &str) -> Option<(u32, Vec<(String, String)>)> {
        let mut values = Vec::new();
        let route = self.walk(0, Some(path.strip_prefix('/')?), &mut values)?;
        let captures = route.names.iter().cloned()
            .zip(values.into_iter().map(String::from)).collect();
        Some((route.id, captures))
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def match(pattern, path):
    """Return (kind of each segment, captures) or None. 0 literal, 1 parameter, 2 catch-all."""
    want, have = pattern[1:].split("/"), path[1:].split("/")
    kinds, captures = [], []
    for i, part in enumerate(want):
        if part.startswith("*"):
            rest = "/".join(have[i:])
            return (kinds + [2], captures + [f"{part[1:]}={rest}"]) if i < len(have) and rest else None
        if i >= len(have):
            return None
        if part.startswith(":"):
            if not have[i]:
                return None
            kinds.append(1)
            captures.append(f"{part[1:]}={have[i]}")
        elif part == have[i]:
            kinds.append(0)
        else:
            return None
    return (kinds, captures) if len(want) == len(have) else None


def shape(pattern):
    return "/".join(p[0] if p[:1] in (":", "*") else "=" + p for p in pattern[1:].split("/"))


def reference(routes, paths, size):
    if size:
        return [str(size * (size - 1) // 2), str(size)]
    out, table, seen = [], [], set()
    for i, pattern in enumerate(routes):
        if shape(pattern) in seen:
            out.append(f"conflict {i}")
        else:
            seen.add(shape(pattern))
            table.append((pattern, i))
    for path in paths:
        found = [(m[0], i, m[1]) for p, i in table if (m := match(p, path))]
        if found:
            _, i, captures = min(found)
            out.append(" ".join([str(i), *captures]))
        else:
            out.append("none")
    return out


def cases():
    rows = [
        (["/users/me/edit", "/users/:id/posts"], ["/users/me/posts", "/users/me/edit", "/users/7/posts", "/users/7/edit", "/users"]),
        (["/"], ["/", "/a", "//"]),
        (["/a", "/a/", "/a/:x"], ["/a", "/a/", "/a/b", "/a/b/"]),
        (["/files/*path", "/files/:name", "/files/readme"], ["/files/readme", "/files/x", "/files/x/y/z", "/files/", "/files", "/files/a/"]),
        (["/users/:id", "/users/:name", "/users/:name/posts", "/f/*a", "/f/*b", "/f/:c"], ["/users/9", "/users/9/posts", "/f/1", "/f/1/2"]),
        (["/:a/:b/c", "/:a/x/*r", "/k/:b/d", "/*all"], ["/k/x/c", "/k/x/d", "/k/y/d", "/k/y/c", "/k/x/", "/k/x/q", "/k", "/z/x/c/d"]),
        (["/a/:b/c/:d/e", "/a/b/:c/d/f", "/:v/b/c/*w"], ["/a/b/c/d/e", "/a/b/c/d/f", "/a/b/c/d/g", "/a/x/c/d/e", "/a/x/c/d/f"]),
        (["/café/:nom", "/*x"], ["/café/thé", "/cafe/the"]),
        (["/:id"], ["/:id", "/*", "/"]),
    ]
    return ([{"routes": r, "paths": p, "size": 0} for r, p in rows]
            + [{"routes": [], "paths": [], "size": 50_000, "_name": "50,000 routes"}])


def build():
    return Problem(slug="route_match", title="Match HTTP routes with parameters", difficulty="hard",
                   summary="tries, backtracking, HashMap, Option, recursion", params=['routes', 'paths', 'size'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

/// Run `work` on its own thread and fail the case if it takes longer than `seconds`.
/// After one case ran out of time the others get 2 seconds, so the learner sees every result.
fn guarded<T: Send + 'static>(seconds: u64, late: &str, work: impl FnOnce() -> T + Send + 'static) -> T {
    static LATE: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
    let seconds = if LATE.load(std::sync::atomic::Ordering::SeqCst) { 2 } else { seconds };
    let (tx, rx) = std::sync::mpsc::channel();
    std::thread::spawn(move || {
        let _ = tx.send(std::panic::catch_unwind(std::panic::AssertUnwindSafe(work)));
    });
    match rx.recv_timeout(std::time::Duration::from_secs(seconds)) {
        Ok(Ok(value)) => value,
        Ok(Err(cause)) => match (cause.downcast_ref::<String>(), cause.downcast_ref::<&str>()) {
            (Some(text), _) => panic!("{text}"),
            (_, Some(text)) => panic!("{text}"),
            _ => panic!("the solution panicked"),
        },
        Err(_) => {
            LATE.store(true, std::sync::atomic::Ordering::SeqCst);
            panic!("{late}")
        }
    }
}
fn main() {
    std::process::exit(gym_io::serve(|args| {
        let routes: Vec<String> = gym_io::arg(args, 0);
        let paths: Vec<String> = gym_io::arg(args, 1);
        let size: u32 = gym_io::arg(args, 2);
        gym_io::timed(move || guarded(10, "too slow: find must not try every route", move || {
            let mut router = Router::new();
            if size > 0 {
                for i in 0..size { router.add(&format!("/team{}/item{i}/:tab", i % 100), i).unwrap(); }
                let (mut ids, mut captures) = (0u64, 0);
                for i in 0..size {
                    let (id, found) = router.find(&format!("/team{}/item{i}/log", i % 100)).unwrap();
                    ids += u64::from(id);
                    captures += found.iter().filter(|(k, v)| k == "tab" && v == "log").count();
                }
                return vec![ids.to_string(), captures.to_string()];
            }
            let mut out = Vec::new();
            for (i, pattern) in routes.iter().enumerate() {
                if let Err(e) = router.add(pattern, i as u32) { out.push(format!("{e} {i}")); }
            }
            for path in &paths {
                out.push(router.find(path).map_or("none".to_string(), |(id, captures)| {
                    let mut line = id.to_string();
                    for (k, v) in captures { line += &format!(" {k}={v}"); }
                    line
                }));
            }
            out
        }))
    }));
}
```

### Editorial
The tree merges shared prefixes, so a lookup follows edges for its own segments and ignores unrelated routes. The order of the three `if` blocks is the priority rule. Returning `None` from a branch hands control to the next block, which is the backtracking step.

Literal and parameter children can both exist at every level. An adversarial table could make a search visit 2^16 nodes for a 16-segment path. Many production routers reject overlapping patterns when they are registered to rule this out.

The two lifetimes on `walk` keep the borrowed route separate from the borrowed path. The search allocates only the vector of slices. Strings are created once, after a route is found.

```rust
use std::collections::HashMap;

struct Route { id: u32, names: Vec<String> }

#[derive(Default)]
struct Node {
    literal: HashMap<String, usize>,
    param: Option<usize>,
    rest: Option<Route>,
    end: Option<Route>,
}

struct Router { nodes: Vec<Node> }

impl Router {
    fn new() -> Self {
        Self { nodes: vec![Node::default()] }
    }

    fn push(&mut self) -> usize {
        self.nodes.push(Node::default());
        self.nodes.len() - 1
    }

    fn add(&mut self, pattern: &str, id: u32) -> Result<(), &'static str> {
        let mut at = 0;
        let mut names = Vec::new();
        for part in pattern[1..].split('/') {
            if let Some(name) = part.strip_prefix('*') {
                names.push(name.to_owned());
                return Self::set(&mut self.nodes[at].rest, Route { id, names });
            }
            at = if let Some(name) = part.strip_prefix(':') {
                names.push(name.to_owned());
                match self.nodes[at].param {
                    Some(next) => next,
                    None => {
                        let next = self.push();
                        self.nodes[at].param = Some(next);
                        next
                    }
                }
            } else {
                match self.nodes[at].literal.get(part) {
                    Some(&next) => next,
                    None => {
                        let next = self.push();
                        self.nodes[at].literal.insert(part.to_owned(), next);
                        next
                    }
                }
            };
        }
        Self::set(&mut self.nodes[at].end, Route { id, names })
    }

    fn set(slot: &mut Option<Route>, route: Route) -> Result<(), &'static str> {
        if slot.is_some() {
            return Err("conflict");
        }
        *slot = Some(route);
        Ok(())
    }

    fn walk<'r, 'p>(
        &'r self, at: usize, path: Option<&'p str>, values: &mut Vec<&'p str>,
    ) -> Option<&'r Route> {
        let node = &self.nodes[at];
        let path = match path {
            Some(path) => path,
            None => return node.end.as_ref(),
        };
        let (part, tail) = match path.split_once('/') {
            Some((part, tail)) => (part, Some(tail)),
            None => (path, None),
        };
        if let Some(&next) = node.literal.get(part) {
            if let Some(route) = self.walk(next, tail, values) {
                return Some(route);
            }
        }
        if let (Some(next), false) = (node.param, part.is_empty()) {
            values.push(part);
            if let Some(route) = self.walk(next, tail, values) {
                return Some(route);
            }
            values.pop();
        }
        if let (Some(route), false) = (&node.rest, path.is_empty()) {
            values.push(path);
            return Some(route);
        }
        None
    }

    fn find(&self, path: &str) -> Option<(u32, Vec<(String, String)>)> {
        let mut values = Vec::new();
        let route = self.walk(0, Some(path.strip_prefix('/')?), &mut values)?;
        let captures = route.names.iter().cloned()
            .zip(values.into_iter().map(String::from)).collect();
        Some((route.id, captures))
    }
}
```

## Join neighbors in a BTreeMap
id: merge_neighbors
minutes: 10
summary: Look up the entries on both sides of a key and merge ranges that touch.
concepts: BTreeMap, range, next_back, intervals

A downloader records which bytes of a file have arrived. Pieces arrive out of order. The map stores disjoint ranges as `start → end`.

```rust
use std::collections::BTreeMap;

fn add(done: &mut BTreeMap<u64, u64>, mut start: u64, mut end: u64) {
    if let Some((&s, &e)) = done.range(..=start).next_back() {
        if e >= start {
            start = s;
            end = end.max(e);
        }
    }
    while let Some((&s, &e)) = done.range(start..=end).next() {
        done.remove(&s);
        end = end.max(e);
    }
    done.insert(start, end);
}

fn main() {
    let mut done = BTreeMap::new();
    add(&mut done, 0, 10);
    add(&mut done, 20, 30);
    add(&mut done, 40, 50);
    assert_eq!(done.len(), 3);

    add(&mut done, 10, 20);
    assert_eq!(done, BTreeMap::from([(0, 30), (40, 50)]));

    add(&mut done, 25, 45);
    assert_eq!(done, BTreeMap::from([(0, 50)]));
}
```

`range(..=start).next_back()` finds the closest range that begins at or before the new one. If the two touch, the new range takes over its start. The loop then absorbs every range that begins inside the new one, including the predecessor.

| Added | Before | After |
|---|---|---|
| 10..20 | 0..10, 20..30, 40..50 | 0..30, 40..50 |
| 25..45 | 0..30, 40..50 | 0..50 |

The pattern `(&s, &e)` copies both numbers out of the map. The borrow from `range` ends there, so `remove` can take `&mut done`. Keep `(s, e)` as references and `remove(s)` fails with E0502.

Each lookup costs O(log n). Every range is removed at most once after it was inserted, so a long sequence of calls stays cheap even though a single call can remove many ranges.

## Write a first-fit memory allocator
id: first_fit
summary: Allocate aligned blocks from one arena, detect invalid frees and merge free neighbors.
difficulty: hard
minutes: 35
concepts: BTreeMap, alignment, fragmentation, allocator

GPU runtimes often reserve one large region and hand out parts of it. Implement the bookkeeping for a region of `size` bytes.

- `alloc(len, align)` returns the lowest offset that is a multiple of `align` and has `len` free bytes, or `None`. `len` is at least 1 and `align` is a power of two. Bytes skipped for alignment stay free.
- `free(offset)` releases the block that starts at `offset` and returns its length. It returns `Err("invalid")` if no live block starts there, which covers double frees.
- `free_blocks()` returns the maximal free ranges as `(offset, len)` in ascending order. Adjacent free ranges must be merged.

In a region of 32 bytes, `alloc(3, 1)` gives 0 and `alloc(8, 8)` gives 8. The free blocks are then `(3, 5)` and `(16, 16)`. `alloc(5, 1)` fills the gap at 3. Sizes go up to `u64::MAX`, so an alignment calculation can overflow.

### Hints
- Keep two maps, one from offset to length for live blocks and one for free blocks.
- Round up with checked_add(align - 1), then clear the low bits with & !(align - 1).
- After picking a free range, remove it and put back the nonempty parts on either side.

### Starter
```rust
struct Region {}

impl Region {
    fn new(size: u64) -> Self {
        Self {}
    }

    fn alloc(&mut self, len: u64, align: u64) -> Option<u64> {
        None
    }

    fn free(&mut self, offset: u64) -> Result<u64, &'static str> {
        Err("invalid")
    }

    fn free_blocks(&self) -> Vec<(u64, u64)> {
        Vec::new()
    }
}
```

### Solution
```rust
use std::collections::BTreeMap;

struct Region {
    free: BTreeMap<u64, u64>,
    live: BTreeMap<u64, u64>,
}

impl Region {
    fn new(size: u64) -> Self {
        let mut free = BTreeMap::new();
        if size > 0 {
            free.insert(0, size);
        }
        Self { free, live: BTreeMap::new() }
    }

    fn alloc(&mut self, len: u64, align: u64) -> Option<u64> {
        let (start, size, offset) = self.free.iter().find_map(|(&start, &size)| {
            let offset = start.checked_add(align - 1)? & !(align - 1);
            let skipped = offset - start;
            (skipped <= size && size - skipped >= len).then(|| (start, size, offset))
        })?;
        self.free.remove(&start);
        if offset > start {
            self.free.insert(start, offset - start);
        }
        let tail = size - (offset - start) - len;
        if tail > 0 {
            self.free.insert(offset + len, tail);
        }
        self.live.insert(offset, len);
        Some(offset)
    }

    fn free(&mut self, offset: u64) -> Result<u64, &'static str> {
        let len = self.live.remove(&offset).ok_or("invalid")?;
        let (mut start, mut size) = (offset, len);
        if let Some((&prev, &prev_len)) = self.free.range(..offset).next_back() {
            if prev + prev_len == offset {
                start = prev;
                size += prev_len;
            }
        }
        if let Some(next_len) = self.free.remove(&(offset + len)) {
            size += next_len;
        }
        self.free.insert(start, size);
        Ok(len)
    }

    fn free_blocks(&self) -> Vec<(u64, u64)> {
        self.free.iter().map(|(&offset, &len)| (offset, len)).collect()
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(size, ops):
    size, live, out = int(size), {}, []

    def gaps():
        found, at = [], 0
        for start in sorted(live):
            if start > at:
                found.append((at, start - at))
            at = start + live[start]
        return found + ([(at, size - at)] if at < size else [])

    for op, a, b in ops:
        a, b = int(a), int(b)
        if op == "alloc":
            answer = "none"
            for start, length in gaps():
                offset = (start + b - 1) // b * b
                if offset + a <= start + length:
                    live[offset] = a
                    answer = str(offset)
                    break
        else:
            answer = str(live.pop(a)) if a in live else "invalid"
        out.append(answer + " | " + " ".join(f"{s}+{n}" for s, n in gaps()))
    return out


def cases():
    top = 2**64 - 1

    def alloc(n, align=1): return ["alloc", str(n), str(align)]
    def free(at): return ["free", str(at), "0"]
    mixed, state = [], 7
    for i in range(160):
        state = state * 48271 % 2147483647
        mixed.append(alloc(state % 40 + 1, 1 << state % 5) if state % 3 else free(state // 7 % 32 * 8))
    rows = [
        (32, [alloc(3), alloc(8, 8), alloc(5), alloc(1), alloc(16, 16), free(3), free(0), free(8)]),
        (0, [alloc(1), free(0)]),
        (10, [alloc(10), alloc(1), free(0), free(0), alloc(11), alloc(10)]),
        (30, [alloc(10), alloc(10), alloc(10), free(0), free(20), free(10), free(15)]),
        (30, [alloc(10), alloc(10), alloc(10), free(10), free(0), alloc(15), alloc(20)]),
        (64, [alloc(1), alloc(1, 64), alloc(1, 32), alloc(31, 2), alloc(30, 2), free(1), free(32)]),
        (top, [alloc(top - 4), alloc(1, 2**63), alloc(2, 4), alloc(1), free(0), alloc(top), free(0)]),
        (top, [alloc(2**63 + 1), alloc(5, 2**63), alloc(2**62, 2**62), free(0), alloc(2**63, 2**63)]),
        (256, mixed),
    ]
    return [{"size": str(s), "ops": ops} for s, ops in rows]


def build():
    return Problem(slug="first_fit", title="Write a first-fit memory allocator", difficulty="hard",
                   summary="BTreeMap, alignment, fragmentation, allocator", params=['size', 'ops'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let size: String = gym_io::arg(args, 0);
        let ops: Vec<(String, String, String)> = gym_io::arg(args, 1);
        gym_io::timed(move || {
            let mut region = Region::new(size.parse().unwrap());
            ops.iter().map(|(op, a, b)| {
                let (a, b): (u64, u64) = (a.parse().unwrap(), b.parse().unwrap());
                let answer = if op == "alloc" {
                    region.alloc(a, b).map_or("none".to_string(), |at| at.to_string())
                } else {
                    region.free(a).map_or_else(String::from, |n| n.to_string())
                };
                let gaps: Vec<_> = region.free_blocks().iter().map(|(s, n)| format!("{s}+{n}")).collect();
                format!("{answer} | {}", gaps.join(" "))
            }).collect::<Vec<_>>()
        })
    }));
}
```

### Editorial
The free map always holds maximal ranges, so a freed block has at most one free neighbor on each side. `range(..offset).next_back()` finds the left one. The right one, if it exists, starts exactly at `offset + len`.

`free` takes O(log n). First fit scans the free ranges and takes O(n) in the worst case. Production allocators group free blocks into size classes to avoid that scan, and give up the guarantee of the lowest address.

Inside `find_map`, the `?` after `checked_add` skips a range whose aligned start would overflow. Comparing `size - skipped >= len` after checking `skipped <= size` avoids a sum that could overflow too.

```rust
use std::collections::BTreeMap;

struct Region {
    free: BTreeMap<u64, u64>,
    live: BTreeMap<u64, u64>,
}

impl Region {
    fn new(size: u64) -> Self {
        let mut free = BTreeMap::new();
        if size > 0 {
            free.insert(0, size);
        }
        Self { free, live: BTreeMap::new() }
    }

    fn alloc(&mut self, len: u64, align: u64) -> Option<u64> {
        let (start, size, offset) = self.free.iter().find_map(|(&start, &size)| {
            let offset = start.checked_add(align - 1)? & !(align - 1);
            let skipped = offset - start;
            (skipped <= size && size - skipped >= len).then(|| (start, size, offset))
        })?;
        self.free.remove(&start);
        if offset > start {
            self.free.insert(start, offset - start);
        }
        let tail = size - (offset - start) - len;
        if tail > 0 {
            self.free.insert(offset + len, tail);
        }
        self.live.insert(offset, len);
        Some(offset)
    }

    fn free(&mut self, offset: u64) -> Result<u64, &'static str> {
        let len = self.live.remove(&offset).ok_or("invalid")?;
        let (mut start, mut size) = (offset, len);
        if let Some((&prev, &prev_len)) = self.free.range(..offset).next_back() {
            if prev + prev_len == offset {
                start = prev;
                size += prev_len;
            }
        }
        if let Some(next_len) = self.free.remove(&(offset + len)) {
            size += next_len;
        }
        self.free.insert(start, size);
        Ok(len)
    }

    fn free_blocks(&self) -> Vec<(u64, u64)> {
        self.free.iter().map(|(&offset, &len)| (offset, len)).collect()
    }
}
```

# 24 · Shared state between threads
Wait for a condition without spinning, hand out work as threads become free and keep slow work outside a lock.

## Sleep until a condition holds
id: condvar_wait
minutes: 12
summary: Pair a Mutex with a Condvar and check the condition again after every wakeup.
concepts: Condvar, Mutex, wait_while, notify_all, spurious wakeup

A server starts four workers and must not accept traffic until all of them have loaded their data. Checking a counter in a loop would burn a core. A `Condvar` lets the server sleep until a worker changes the counter.

```rust
use std::sync::{Condvar, Mutex};
use std::thread;

struct Pending { left: Mutex<usize>, changed: Condvar }

impl Pending {
    fn new(n: usize) -> Self {
        Self { left: Mutex::new(n), changed: Condvar::new() }
    }

    fn done(&self) {
        let mut left = self.left.lock().unwrap();
        *left -= 1;
        if *left == 0 {
            self.changed.notify_all();
        }
    }

    fn wait(&self) {
        let left = self.left.lock().unwrap();
        let left = self.changed.wait_while(left, |n| *n > 0).unwrap();
        assert_eq!(*left, 0);
    }
}

fn main() {
    let pending = Pending::new(4);
    let loaded = Mutex::new(Vec::new());
    thread::scope(|s| {
        for id in 0..4 {
            let (pending, loaded) = (&pending, &loaded);
            s.spawn(move || {
                loaded.lock().unwrap().push(id);
                pending.done();
            });
        }
        pending.wait();
        assert_eq!(loaded.lock().unwrap().len(), 4);
    });
}
```

`wait_while` takes the guard, releases the mutex and sleeps as one step. When it wakes it locks the mutex again and evaluates the closure. It returns only when the closure is false. A plain `wait` can return with no notification at all, so it needs a loop around it.

Follow the case where all workers finish before the server calls `wait`. The notification reaches nobody and is not stored. The server still returns at once because it checks the count before sleeping. The count is the state. The notification only says that it may have changed.

Change the count while holding the mutex. If `left` were an atomic changed without the lock, a worker could update it and notify between the server's check and its sleep. The server would then sleep forever.

`notify_one` wakes a single waiter. Use it when any one waiter can make progress. If waiters wait for different conditions on the same condvar, the one woken may be unable to proceed while the right one keeps sleeping.

## Build a bounded job queue
id: job_queue
summary: Build a blocking queue with backpressure and a shutdown that delivers accepted jobs.
difficulty: hard
minutes: 35
concepts: Mutex, Condvar, backpressure, shutdown, VecDeque

Implement `Queue<T>`, shared by reference between producers and consumers. `T` has no `Clone` bound.

- `push` waits while the queue holds `capacity` items. It returns `Err(item)` if the queue is closed, including when it closes during the wait, so the caller gets the item back.
- `pop` waits while the queue is empty and open. It returns `None` only when the queue is closed and empty. Items accepted before `close` are still delivered in order.
- `close` wakes every waiting thread. Calling it twice is harmless.

The capacity is at least 1. The grader checks single-threaded sequences, threads that are already blocked when `close` arrives, and 8 producers with 8 consumers. A case fails if a thread stays blocked.

### Hints
- Put the VecDeque and the closed flag behind one Mutex. Both conditions depend on them.
- Use one Condvar for producers and another for consumers. A successful pop notifies producers and a successful push notifies consumers.
- After waiting in pop, call pop_front. An empty queue at that point must be closed.

### Starter
```rust
struct Queue<T> {
    items: std::sync::Mutex<Vec<T>>,
}

impl<T> Queue<T> {
    fn new(capacity: usize) -> Self {
        Self { items: Default::default() }
    }

    fn push(&self, item: T) -> Result<(), T> {
        Err(item)
    }

    fn pop(&self) -> Option<T> {
        None
    }

    fn close(&self) {}
}
```

### Solution
```rust
use std::collections::VecDeque;
use std::sync::{Condvar, Mutex};

struct State<T> { items: VecDeque<T>, closed: bool }

struct Queue<T> {
    capacity: usize,
    state: Mutex<State<T>>,
    not_full: Condvar,
    not_empty: Condvar,
}

impl<T> Queue<T> {
    fn new(capacity: usize) -> Self {
        Self {
            capacity,
            state: Mutex::new(State { items: VecDeque::new(), closed: false }),
            not_full: Condvar::new(),
            not_empty: Condvar::new(),
        }
    }

    fn push(&self, item: T) -> Result<(), T> {
        let state = self.state.lock().unwrap();
        let mut state = self.not_full
            .wait_while(state, |s| !s.closed && s.items.len() == self.capacity).unwrap();
        if state.closed {
            return Err(item);
        }
        state.items.push_back(item);
        drop(state);
        self.not_empty.notify_one();
        Ok(())
    }

    fn pop(&self) -> Option<T> {
        let state = self.state.lock().unwrap();
        let mut state = self.not_empty
            .wait_while(state, |s| !s.closed && s.items.is_empty()).unwrap();
        let item = state.items.pop_front();
        drop(state);
        if item.is_some() {
            self.not_full.notify_one();
        }
        item
    }

    fn close(&self) {
        self.state.lock().unwrap().closed = true;
        self.not_full.notify_all();
        self.not_empty.notify_all();
    }
}
```

### Files
```python file=problem.py
from collections import deque

from gymkit.spec import Problem


def reference(mode, capacity, ops, threads):
    if mode == "script":
        q, closed, out = deque(), False, []
        for op, x in ops:
            if op == "push":
                out.append(f"returned {x}" if closed else "ok")
                if not closed:
                    q.append(x)
            elif op == "pop":
                out.append(str(q.popleft()) if q else "none")
            else:
                closed = True
        return out
    if mode == "blocked push":
        return ["accepted " + str(capacity), "returned 1", "drained " + str(capacity)]
    if mode == "blocked pop":
        return ["none"] * threads[0]
    producers, each, _ = threads
    return [str(producers * each), "each once", "in order"]


def cases():
    rows = [
        ("script", 2, [["push", 1], ["push", 2], ["pop", 0], ["push", 3], ["pop", 0], ["pop", 0]], []),
        ("script", 3, [["push", 5], ["push", 6], ["close", 0], ["push", 7], ["pop", 0], ["pop", 0], ["pop", 0], ["close", 0], ["pop", 0]], []),
        ("script", 1, [["close", 0], ["pop", 0], ["push", 9]], []),
        ("blocked push", 1, [], []),
        ("blocked push", 5, [], []),
        ("blocked pop", 1, [], [6]),
        ("threads", 1, [], [1, 2000, 1]),
        ("threads", 1, [], [8, 2000, 8]),
        ("threads", 64, [], [8, 10000, 2]),
        ("threads", 3, [], [2, 10000, 8]),
    ]
    return [dict(zip(["mode", "capacity", "ops", "threads"], r)) for r in rows]


def build():
    return Problem(slug="job_queue", title="Build a bounded job queue", difficulty="hard",
                   summary="Mutex, Condvar, backpressure, shutdown, VecDeque", params=['mode', 'capacity', 'ops', 'threads'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

/// Run `work` on its own thread and fail the case if it takes longer than `seconds`.
/// After one case ran out of time the others get 2 seconds, so the learner sees every result.
fn guarded<T: Send + 'static>(seconds: u64, late: &str, work: impl FnOnce() -> T + Send + 'static) -> T {
    static LATE: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
    let seconds = if LATE.load(std::sync::atomic::Ordering::SeqCst) { 2 } else { seconds };
    let (tx, rx) = std::sync::mpsc::channel();
    std::thread::spawn(move || {
        let _ = tx.send(std::panic::catch_unwind(std::panic::AssertUnwindSafe(work)));
    });
    match rx.recv_timeout(std::time::Duration::from_secs(seconds)) {
        Ok(Ok(value)) => value,
        Ok(Err(cause)) => match (cause.downcast_ref::<String>(), cause.downcast_ref::<&str>()) {
            (Some(text), _) => panic!("{text}"),
            (_, Some(text)) => panic!("{text}"),
            _ => panic!("the solution panicked"),
        },
        Err(_) => {
            LATE.store(true, std::sync::atomic::Ordering::SeqCst);
            panic!("{late}")
        }
    }
}
struct Job(usize);

fn check(mode: String, capacity: usize, ops: Vec<(String, usize)>, threads: Vec<usize>) -> Vec<String> {
    use std::sync::atomic::{AtomicUsize, Ordering::SeqCst};
    let pause = || std::thread::sleep(std::time::Duration::from_millis(60));
    let queue = std::sync::Arc::new(Queue::new(capacity));
    match mode.as_str() {
        "script" => {
            let mut out = Vec::new();
            for (op, x) in ops {
                match op.as_str() {
                    "push" => out.push(queue.push(Job(x)).map_or_else(|j| format!("returned {}", j.0), |_| "ok".into())),
                    "pop" => out.push(queue.pop().map_or("none".into(), |j| j.0.to_string())),
                    _ => queue.close(),
                }
            }
            out
        }
        "blocked push" => {
            let accepted = std::sync::Arc::new(AtomicUsize::new(0));
            let (q, count) = (queue.clone(), accepted.clone());
            let producer = std::thread::spawn(move || {
                let mut refused = 0;
                for i in 0..capacity + 1 {
                    match q.push(Job(i)) {
                        Ok(()) => { count.fetch_add(1, SeqCst); }
                        Err(_) => refused += 1,
                    }
                }
                refused
            });
            let start = std::time::Instant::now();
            while accepted.load(SeqCst) < capacity && start.elapsed().as_secs() < 3 { std::thread::yield_now(); }
            pause();
            let before = accepted.load(SeqCst);
            queue.close();
            let refused = producer.join().unwrap();
            let mut drained = 0;
            while queue.pop().is_some() { drained += 1; }
            vec![format!("accepted {before}"), format!("returned {refused}"), format!("drained {drained}")]
        }
        "blocked pop" => {
            let waiting: Vec<_> = (0..threads[0]).map(|_| {
                let q = queue.clone();
                std::thread::spawn(move || q.pop().map_or("none".to_string(), |j| j.0.to_string()))
            }).collect();
            pause();
            queue.close();
            waiting.into_iter().map(|t| t.join().unwrap()).collect()
        }
        _ => {
            let (producers, each, consumers) = (threads[0], threads[1], threads[2]);
            let readers: Vec<_> = (0..consumers).map(|_| {
                let q = queue.clone();
                std::thread::spawn(move || {
                    let mut got = Vec::new();
                    while let Some(job) = q.pop() { got.push(job.0); }
                    got
                })
            }).collect();
            let writers: Vec<_> = (0..producers).map(|p| {
                let q = queue.clone();
                std::thread::spawn(move || for i in 0..each { assert!(q.push(Job(p * each + i)).is_ok(), "push failed on an open queue"); })
            }).collect();
            for w in writers { w.join().unwrap(); }
            queue.close();
            let mut seen = vec![0; producers * each];
            let (mut total, mut ordered) = (0, true);
            for r in readers {
                let mut last = vec![None; producers];
                for x in r.join().unwrap() {
                    total += 1;
                    seen[x] += 1;
                    ordered &= last[x / each] < Some(x);
                    last[x / each] = Some(x);
                }
            }
            vec![total.to_string(),
                 if seen.iter().all(|&n| n == 1) { "each once" } else { "lost or repeated" }.into(),
                 if ordered { "in order" } else { "out of order" }.into()]
        }
    }
}

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let mode: String = gym_io::arg(args, 0);
        let capacity: usize = gym_io::arg(args, 1);
        let ops: Vec<(String, usize)> = gym_io::arg(args, 2);
        let threads: Vec<usize> = gym_io::arg(args, 3);
        gym_io::timed(move || guarded(10, "a thread stayed blocked", move || check(mode, capacity, ops, threads)))
    }));
}
```

### Editorial
Both predicates include `closed`, so a sleeping thread can always leave after `close`. The order of the checks after waking then decides the behavior. `push` tests `closed` first and hands the item back. `pop` tries the queue first, so accepted jobs are delivered before `None`.

`close` uses `notify_all` because every sleeper has to leave. With `notify_one`, one consumer would exit and the rest would sleep forever. Each push adds a single item, so waking one consumer is enough there.

A producer that is waiting still owns its item. Returning it in `Err` lets the caller retry elsewhere or write it to disk, which matters when `T` cannot be cloned. The standard `sync_channel` makes the same choice with `SendError`.

```rust
use std::collections::VecDeque;
use std::sync::{Condvar, Mutex};

struct State<T> { items: VecDeque<T>, closed: bool }

struct Queue<T> {
    capacity: usize,
    state: Mutex<State<T>>,
    not_full: Condvar,
    not_empty: Condvar,
}

impl<T> Queue<T> {
    fn new(capacity: usize) -> Self {
        Self {
            capacity,
            state: Mutex::new(State { items: VecDeque::new(), closed: false }),
            not_full: Condvar::new(),
            not_empty: Condvar::new(),
        }
    }

    fn push(&self, item: T) -> Result<(), T> {
        let state = self.state.lock().unwrap();
        let mut state = self.not_full
            .wait_while(state, |s| !s.closed && s.items.len() == self.capacity).unwrap();
        if state.closed {
            return Err(item);
        }
        state.items.push_back(item);
        drop(state);
        self.not_empty.notify_one();
        Ok(())
    }

    fn pop(&self) -> Option<T> {
        let state = self.state.lock().unwrap();
        let mut state = self.not_empty
            .wait_while(state, |s| !s.closed && s.items.is_empty()).unwrap();
        let item = state.items.pop_front();
        drop(state);
        if item.is_some() {
            self.not_full.notify_one();
        }
        item
    }

    fn close(&self) {
        self.state.lock().unwrap().closed = true;
        self.not_full.notify_all();
        self.not_empty.notify_all();
    }
}
```

## Hand out work one index at a time
id: work_sharing
minutes: 11
summary: Let workers claim the next index from an atomic counter so slow items do not hold up a fixed share.
concepts: AtomicUsize, fetch_add, thread::scope, load balancing

Splitting a batch into equal chunks works when all items cost the same. If one chunk holds the slow items, its worker finishes last while the others sit idle. Workers can claim items one at a time instead.

```rust
use std::sync::atomic::{AtomicUsize, Ordering};
use std::thread;

fn steps(mut n: u64) -> u32 {
    let mut count = 0;
    while n != 1 {
        n = if n % 2 == 0 { n / 2 } else { 3 * n + 1 };
        count += 1;
    }
    count
}

fn longest(inputs: &[u64], workers: usize) -> Option<(u32, u64)> {
    let next = AtomicUsize::new(0);
    thread::scope(|s| {
        let handles: Vec<_> = (0..workers).map(|_| {
            s.spawn(|| {
                let mut best = None;
                while let Some(&n) = inputs.get(next.fetch_add(1, Ordering::Relaxed)) {
                    best = best.max(Some((steps(n), n)));
                }
                best
            })
        }).collect();
        handles.into_iter().filter_map(|h| h.join().unwrap()).max()
    })
}

fn main() {
    assert_eq!(longest(&[1, 7, 27, 8, 97], 3), Some((118, 97)));
    assert_eq!(longest(&[], 3), None);
}
```

`fetch_add` returns the old value and advances the counter in one step, so two workers never receive the same index. Each worker keeps its own `best` in a local variable. Threads touch shared memory once per item instead of locking a common result.

`Relaxed` is enough. The counter only divides the indices. The inputs existed before the threads started, and joining a thread makes its result visible to the caller.

The `collect` matters. Iterator adapters are lazy, so mapping straight from `spawn` to `join` would start one worker, wait for it and only then start the next.

For very cheap items the atomic operation can cost more than the work. Claim a block of 64 indices with `fetch_add(64, …)` in that case.

## Map in parallel and stop at the first error
id: parallel_map
summary: Run a fallible function over a slice on several threads, keep the input order and stop early on failure.
difficulty: hard
minutes: 35
concepts: thread::scope, AtomicUsize, Result, generics, Sync, Send

Implement `parallel_map`. Call `f` once per item on up to `workers` threads and return the results in input order. `workers` is at least 1.

If any call fails, return the error that a sequential loop would have returned, which is the one with the smallest index. Once a call has failed, workers must not start more items beyond the ones they already hold.

Item costs vary. The grader makes the first item wait until every other item has finished, which deadlocks a version that splits the slice into fixed chunks. It also counts how many calls overlap and how many start after a failure.

For `["4", "x", "7", "y"]` and a parser, return the error for `"x"` even if `"y"` fails earlier on the clock.

### Hints
- Hand out indices in ascending order. When index i fails, every smaller index has already been claimed and will finish.
- Let each worker return its own Vec of (index, result) pairs and combine them after joining.
- An AtomicBool can tell workers to stop. Check it before claiming an index.

### Starter
```rust
fn parallel_map<T, R, E, F>(items: &[T], workers: usize, f: F) -> Result<Vec<R>, E>
where
    T: Sync,
    R: Send,
    E: Send,
    F: Fn(&T) -> Result<R, E> + Sync,
{
    items.iter().map(f).collect()
}
```

### Solution
```rust
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};

fn parallel_map<T, R, E, F>(items: &[T], workers: usize, f: F) -> Result<Vec<R>, E>
where
    T: Sync,
    R: Send,
    E: Send,
    F: Fn(&T) -> Result<R, E> + Sync,
{
    let next = AtomicUsize::new(0);
    let failed = AtomicBool::new(false);
    let work = || {
        let mut done = Vec::new();
        while !failed.load(Ordering::Relaxed) {
            let i = next.fetch_add(1, Ordering::Relaxed);
            let item = match items.get(i) {
                Some(item) => item,
                None => break,
            };
            let result = f(item);
            if result.is_err() {
                failed.store(true, Ordering::Relaxed);
            }
            done.push((i, result));
        }
        done
    };
    let mut all: Vec<_> = std::thread::scope(|s| {
        let handles: Vec<_> = (0..workers.min(items.len())).map(|_| s.spawn(&work)).collect();
        handles.into_iter().flat_map(|h| h.join().unwrap()).collect()
    });
    all.sort_unstable_by_key(|(i, _)| *i);
    all.into_iter().map(|(_, result)| result).collect()
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(mode, items, workers):
    if mode == "uneven":
        return ["ok", "overlapped", "finished"]
    if mode == "stop":
        return ["error 5", "stopped early"]
    if mode == "bound":
        return ["ok", f"peak {workers}"]
    for x in items:
        if not x.lstrip("-").isdigit():
            return ["error " + x]
    return ["ok"] + [str(int(x) * 2) for x in items]


def cases():
    rows = [
        ("values", ["4", "x", "7", "y"], 3),
        ("values", [], 4),
        ("values", ["5"], 8),
        ("values", [str(i * 37 % 101 - 50) for i in range(500)], 4),
        ("values", [str(i) if i not in (90, 91, 300) else f"bad{i}" for i in range(400)], 8),
        ("values", ["1", "2", "z"], 1),
        ("uneven", [], 2),
        ("uneven", [], 4),
        ("bound", [], 3),
        ("stop", [], 4),
    ]
    return [dict(zip(["mode", "items", "workers"], r)) for r in rows]


def build():
    return Problem(slug="parallel_map", title="Map in parallel and stop at the first error", difficulty="hard",
                   summary="thread::scope, AtomicUsize, Result, generics, Sync, Send", params=['mode', 'items', 'workers'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

/// Run `work` on its own thread and fail the case if it takes longer than `seconds`.
/// After one case ran out of time the others get 2 seconds, so the learner sees every result.
fn guarded<T: Send + 'static>(seconds: u64, late: &str, work: impl FnOnce() -> T + Send + 'static) -> T {
    static LATE: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
    let seconds = if LATE.load(std::sync::atomic::Ordering::SeqCst) { 2 } else { seconds };
    let (tx, rx) = std::sync::mpsc::channel();
    std::thread::spawn(move || {
        let _ = tx.send(std::panic::catch_unwind(std::panic::AssertUnwindSafe(work)));
    });
    match rx.recv_timeout(std::time::Duration::from_secs(seconds)) {
        Ok(Ok(value)) => value,
        Ok(Err(cause)) => match (cause.downcast_ref::<String>(), cause.downcast_ref::<&str>()) {
            (Some(text), _) => panic!("{text}"),
            (_, Some(text)) => panic!("{text}"),
            _ => panic!("the solution panicked"),
        },
        Err(_) => {
            LATE.store(true, std::sync::atomic::Ordering::SeqCst);
            panic!("{late}")
        }
    }
}
fn check(mode: String, items: Vec<String>, workers: usize) -> Vec<String> {
    use std::sync::atomic::{AtomicUsize as Count, Ordering::SeqCst};
    use std::time::{Duration, Instant};
    struct Opaque(usize);
    let nap = |ms| std::thread::sleep(Duration::from_millis(ms));
    match mode.as_str() {
        "uneven" => {
            let ids: Vec<Opaque> = (0..40).map(Opaque).collect();
            let done = Count::new(0);
            let result = parallel_map(&ids, workers, |x| {
                if x.0 == 0 {
                    let start = Instant::now();
                    while done.load(SeqCst) < 39 {
                        if start.elapsed() > Duration::from_secs(3) {
                            return Err("item 0 held up the items behind it".to_string());
                        }
                        nap(1);
                    }
                }
                done.fetch_add(1, SeqCst);
                Ok(x.0)
            });
            match result {
                Ok(v) => vec![if v == (0..40).collect::<Vec<_>>() { "ok" } else { "wrong order" }.into(),
                              "overlapped".into(),
                              if done.load(SeqCst) == 40 { "finished" } else { "repeated calls" }.into()],
                Err(e) => vec![e],
            }
        }
        "bound" => {
            let ids: Vec<usize> = (0..30).collect();
            let (now, peak) = (Count::new(0), Count::new(0));
            let result = parallel_map(&ids, workers, |&x| {
                peak.fetch_max(now.fetch_add(1, SeqCst) + 1, SeqCst);
                let start = Instant::now();
                while peak.load(SeqCst) < workers && start.elapsed() < Duration::from_secs(2) { nap(1); }
                nap(2);
                now.fetch_sub(1, SeqCst);
                Ok::<_, String>(x)
            });
            vec![if result == Ok(ids) { "ok" } else { "wrong result" }.into(), format!("peak {}", peak.load(SeqCst))]
        }
        "stop" => {
            let ids: Vec<usize> = (0..2000).collect();
            let calls = Count::new(0);
            let result = parallel_map(&ids, workers, |&x| {
                calls.fetch_add(1, SeqCst);
                if x == 5 { return Err(x); }
                nap(2);
                Ok(x)
            });
            let calls = calls.load(SeqCst);
            vec![result.map_or_else(|e| format!("error {e}"), |_| "no error".into()),
                 if calls < 1000 { "stopped early".into() } else { format!("{calls} calls for 2000 items") }]
        }
        _ => {
            let result = parallel_map(&items, workers, |x| x.parse::<i64>().map(|n| n * 2).map_err(|_| x.clone()));
            match result {
                Ok(v) => std::iter::once("ok".to_string()).chain(v.iter().map(|n| n.to_string())).collect(),
                Err(e) => vec![format!("error {e}")],
            }
        }
    }
}

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let mode: String = gym_io::arg(args, 0);
        let items: Vec<String> = gym_io::arg(args, 1);
        let workers: usize = gym_io::arg(args, 2);
        gym_io::timed(move || guarded(10, "the call did not return", move || check(mode, items, workers)))
    }));
}
```

### Editorial
The atomic counter gives items out in ascending order. When item i fails, items 0 through i − 1 already belong to some worker, and workers always finish what they claimed. The smallest failing index is therefore present in the combined results on every run.

After sorting, `collect` into `Result<Vec<_>, _>` stops at the first error. The indices may have gaps after a failure, but every gap lies beyond that error.

`failed` can use `Relaxed` ordering. A worker that sees the flag late starts one extra item, which changes nothing in the result. The results themselves travel through `join`.

Passing `&work` to `spawn` lets every thread share one closure. That compiles because everything it captures is `Sync`.

```rust
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};

fn parallel_map<T, R, E, F>(items: &[T], workers: usize, f: F) -> Result<Vec<R>, E>
where
    T: Sync,
    R: Send,
    E: Send,
    F: Fn(&T) -> Result<R, E> + Sync,
{
    let next = AtomicUsize::new(0);
    let failed = AtomicBool::new(false);
    let work = || {
        let mut done = Vec::new();
        while !failed.load(Ordering::Relaxed) {
            let i = next.fetch_add(1, Ordering::Relaxed);
            let item = match items.get(i) {
                Some(item) => item,
                None => break,
            };
            let result = f(item);
            if result.is_err() {
                failed.store(true, Ordering::Relaxed);
            }
            done.push((i, result));
        }
        done
    };
    let mut all: Vec<_> = std::thread::scope(|s| {
        let handles: Vec<_> = (0..workers.min(items.len())).map(|_| s.spawn(&work)).collect();
        handles.into_iter().flat_map(|h| h.join().unwrap()).collect()
    });
    all.sort_unstable_by_key(|(i, _)| *i);
    all.into_iter().map(|(_, result)| result).collect()
}
```

## Do slow work without holding the lock
id: work_outside_lock
minutes: 12
summary: Record that work has started, release the lock while it runs, then store the result and wake the waiters.
concepts: Mutex, Condvar, state machine, enum, contention

Several requests need the same access token. The first one should fetch it and the rest should wait for that result. Holding the mutex during the fetch would also block callers that only want to look at the state.

```rust
use std::sync::{Condvar, Mutex};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::thread;

enum State { Empty, Fetching, Ready(String) }

struct Token { state: Mutex<State>, changed: Condvar }

impl Token {
    fn get(&self, fetch: impl FnOnce() -> String) -> String {
        let mut state = self.state.lock().unwrap();
        loop {
            match &*state {
                State::Ready(text) => return text.clone(),
                State::Fetching => state = self.changed.wait(state).unwrap(),
                State::Empty => break,
            }
        }
        *state = State::Fetching;
        drop(state);

        let text = fetch();

        *self.state.lock().unwrap() = State::Ready(text.clone());
        self.changed.notify_all();
        text
    }
}

fn main() {
    let token = Token { state: Mutex::new(State::Empty), changed: Condvar::new() };
    let calls = AtomicUsize::new(0);
    thread::scope(|s| {
        for _ in 0..4 {
            s.spawn(|| {
                let text = token.get(|| {
                    calls.fetch_add(1, Ordering::Relaxed);
                    "t-91".to_string()
                });
                assert_eq!(text, "t-91");
            });
        }
    });
    assert_eq!(calls.load(Ordering::Relaxed), 1);
}
```

`Fetching` is a promise made under the lock. A caller that sees it knows someone else is doing the work, even though the mutex is free. Without that state, two callers could both see `Empty` and both fetch.

The loop handles three cases in one place. A waiter wakes up, matches again and usually finds `Ready`. `break` leaves the loop with the guard still held, so no other caller can get between the check and the assignment.

What happens if `fetch` panics? The thread unwinds past the line that stores `Ready`. The state stays `Fetching` and every waiter sleeps forever. The mutex is not poisoned because the panic happened while it was unlocked. A guard whose `Drop` resets the state, like the one in chapter 11, closes this gap.

## Load each key once
id: single_flight
summary: Share one load between concurrent callers of a key without blocking other keys or hanging after a panic.
difficulty: hard
minutes: 45
concepts: Mutex, Condvar, Drop, HashMap, panic safety

When a popular cache entry is missing, a thousand requests can send the same query to the database at once. Implement `Loads<V>` to prevent that.

`get(key, load)` returns a clone of the stored value if there is one. If another thread is loading that key, wait for its result. Otherwise call `load`, store the value and return it.

- Concurrent calls for one key run a single `load`.
- Loads of different keys run at the same time. Do not hold a lock while calling `load`.
- If `load` panics, the panic reaches its caller. A thread waiting for that key must then try its own `load`. Nobody may hang.

Values are never removed. The grader runs loads that wait for one another across keys, and a load that panics while other callers wait.

### Hints
- Store an enum per key with one variant for a running load and one for a finished value.
- After every wakeup, look the key up again. It may be ready, still loading or gone.
- Create a guard before calling load. If its Drop runs while the entry is still marked as loading, remove the entry and wake the waiters.

### Starter
```rust
struct Loads<V> {
    values: std::sync::Mutex<std::collections::HashMap<String, V>>,
}

impl<V: Clone> Loads<V> {
    fn new() -> Self {
        Self { values: Default::default() }
    }

    fn get(&self, key: &str, load: impl FnOnce() -> V) -> V {
        load()
    }
}
```

### Solution
```rust
use std::collections::HashMap;
use std::sync::{Condvar, Mutex};

enum Slot<V> { Loading, Ready(V) }

struct Loads<V> {
    slots: Mutex<HashMap<String, Slot<V>>>,
    changed: Condvar,
}

struct Running<'a, V> { loads: &'a Loads<V>, key: &'a str }

impl<V> Drop for Running<'_, V> {
    fn drop(&mut self) {
        let mut slots = self.loads.slots.lock().unwrap();
        if let Some(Slot::Loading) = slots.get(self.key) {
            slots.remove(self.key);
        }
        drop(slots);
        self.loads.changed.notify_all();
    }
}

impl<V: Clone> Loads<V> {
    fn new() -> Self {
        Self { slots: Mutex::new(HashMap::new()), changed: Condvar::new() }
    }

    fn get(&self, key: &str, load: impl FnOnce() -> V) -> V {
        let mut slots = self.slots.lock().unwrap();
        loop {
            match slots.get(key) {
                Some(Slot::Ready(value)) => return value.clone(),
                Some(Slot::Loading) => slots = self.changed.wait(slots).unwrap(),
                None => break,
            }
        }
        slots.insert(key.to_owned(), Slot::Loading);
        drop(slots);

        let _running = Running { loads: self, key };
        let value = load();
        let stored = value.clone();
        self.slots.lock().unwrap().insert(key.to_owned(), Slot::Ready(stored));
        value
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(mode, threads, keys):
    if mode == "sequence":
        seen, out = {}, []
        for i, key in enumerate(keys):
            out.append(f"{seen.setdefault(key, f'{key}{i}')}")
        return out + [f"loads {len(seen)}"]
    if mode == "same key":
        return ["one value", "loads 1"]
    if mode == "different keys":
        return ["loads overlapped"]
    return ["panic reached 1 caller", f"{threads - 1} callers got a value", "loads 2"]


def cases():
    rows = [
        ("sequence", 1, ["a", "b", "a", "", "b", ""]),
        ("same key", 8, []),
        ("different keys", 2, []),
        ("different keys", 6, []),
        ("panic", 2, []),
        ("panic", 8, []),
    ]
    return [dict(zip(["mode", "threads", "keys"], r)) for r in rows]


def build():
    return Problem(slug="single_flight", title="Load each key once", difficulty="hard",
                   summary="Mutex, Condvar, Drop, HashMap, panic safety", params=['mode', 'threads', 'keys'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

/// Run `work` on its own thread and fail the case if it takes longer than `seconds`.
/// After one case ran out of time the others get 2 seconds, so the learner sees every result.
fn guarded<T: Send + 'static>(seconds: u64, late: &str, work: impl FnOnce() -> T + Send + 'static) -> T {
    static LATE: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
    let seconds = if LATE.load(std::sync::atomic::Ordering::SeqCst) { 2 } else { seconds };
    let (tx, rx) = std::sync::mpsc::channel();
    std::thread::spawn(move || {
        let _ = tx.send(std::panic::catch_unwind(std::panic::AssertUnwindSafe(work)));
    });
    match rx.recv_timeout(std::time::Duration::from_secs(seconds)) {
        Ok(Ok(value)) => value,
        Ok(Err(cause)) => match (cause.downcast_ref::<String>(), cause.downcast_ref::<&str>()) {
            (Some(text), _) => panic!("{text}"),
            (_, Some(text)) => panic!("{text}"),
            _ => panic!("the solution panicked"),
        },
        Err(_) => {
            LATE.store(true, std::sync::atomic::Ordering::SeqCst);
            panic!("{late}")
        }
    }
}
fn check(mode: String, threads: usize, keys: Vec<String>) -> Vec<String> {
    use std::sync::{Arc, atomic::{AtomicUsize as Count, Ordering::SeqCst}};
    use std::time::{Duration, Instant};
    let loads = Arc::new(Loads::<String>::new());
    let calls = Arc::new(Count::new(0));
    let nap = |ms| std::thread::sleep(Duration::from_millis(ms));
    match mode.as_str() {
        "sequence" => {
            let mut out: Vec<String> = keys.iter().enumerate().map(|(i, key)| loads.get(key, || {
                calls.fetch_add(1, SeqCst);
                format!("{key}{i}")
            })).collect();
            out.push(format!("loads {}", calls.load(SeqCst)));
            out
        }
        "different keys" => {
            let workers: Vec<_> = (0..threads).map(|i| {
                let (loads, calls) = (loads.clone(), calls.clone());
                std::thread::spawn(move || {
                    let mut met = false;
                    loads.get(&i.to_string(), || {
                        calls.fetch_add(1, SeqCst);
                        let start = Instant::now();
                        while calls.load(SeqCst) < threads && start.elapsed() < Duration::from_secs(2) { nap(1); }
                        met = calls.load(SeqCst) == threads;
                        String::new()
                    });
                    met
                })
            }).collect();
            let met: Vec<bool> = workers.into_iter().map(|w| w.join().unwrap()).collect();
            vec![if met.iter().all(|&m| m) { "loads overlapped" } else { "one load waited for another key" }.into()]
        }
        _ => {
            let fail = mode == "panic";
            let workers: Vec<_> = (0..threads).map(|i| {
                let (loads, calls) = (loads.clone(), calls.clone());
                std::thread::spawn(move || {
                    loads.get("k", || {
                        let first = calls.fetch_add(1, SeqCst) == 0;
                        nap(80);
                        if fail && first { panic!("load failed"); }
                        i.to_string()
                    })
                })
            }).collect();
            let results: Vec<_> = workers.into_iter().map(|w| w.join()).collect();
            let values: Vec<&String> = results.iter().filter_map(|r| r.as_ref().ok()).collect();
            let same = values.windows(2).all(|p| p[0] == p[1]);
            let count = format!("loads {}", calls.load(SeqCst));
            if fail {
                vec![format!("panic reached {} caller", threads - values.len()),
                     if same { format!("{} callers got a value", values.len()) } else { "different values".into() }, count]
            } else {
                vec![if same { "one value" } else { "different values" }.into(), count]
            }
        }
    }
}

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let mode: String = gym_io::arg(args, 0);
        let threads: usize = gym_io::arg(args, 1);
        let keys: Vec<String> = gym_io::arg(args, 2);
        gym_io::timed(move || guarded(10, "a caller is still waiting", move || check(mode, threads, keys)))
    }));
}
```

### Editorial
Each key is absent, loading or ready. Every change of state happens under the mutex, and `load` runs with the mutex released. Loads for different keys therefore overlap, while a second caller for the same key finds `Loading` and sleeps.

The guard runs on success and on panic. After a success the slot holds `Ready`, so the guard only sends the notification. After a panic the slot still says `Loading`. The guard removes it, and the first waiter to wake finds the key absent and becomes the new loader.

One condvar serves all keys, so finishing any load wakes every waiter in the map. With many keys in flight, a separate `Arc<(Mutex<…>, Condvar)>` per key avoids those wakeups.

If a load calls `get` for its own key, it waits for itself. Detecting that needs a record of which thread owns each load.

```rust
use std::collections::HashMap;
use std::sync::{Condvar, Mutex};

enum Slot<V> { Loading, Ready(V) }

struct Loads<V> {
    slots: Mutex<HashMap<String, Slot<V>>>,
    changed: Condvar,
}

struct Running<'a, V> { loads: &'a Loads<V>, key: &'a str }

impl<V> Drop for Running<'_, V> {
    fn drop(&mut self) {
        let mut slots = self.loads.slots.lock().unwrap();
        if let Some(Slot::Loading) = slots.get(self.key) {
            slots.remove(self.key);
        }
        drop(slots);
        self.loads.changed.notify_all();
    }
}

impl<V: Clone> Loads<V> {
    fn new() -> Self {
        Self { slots: Mutex::new(HashMap::new()), changed: Condvar::new() }
    }

    fn get(&self, key: &str, load: impl FnOnce() -> V) -> V {
        let mut slots = self.slots.lock().unwrap();
        loop {
            match slots.get(key) {
                Some(Slot::Ready(value)) => return value.clone(),
                Some(Slot::Loading) => slots = self.changed.wait(slots).unwrap(),
                None => break,
            }
        }
        slots.insert(key.to_owned(), Slot::Loading);
        drop(slots);

        let _running = Running { loads: self, key };
        let value = load();
        let stored = value.clone();
        self.slots.lock().unwrap().insert(key.to_owned(), Slot::Ready(stored));
        value
    }
}
```

# 25 · Build an async executor
Schedule futures by their wakeups, block when nothing is ready and limit how many run at once.

## Turn a wakeup into a queue entry
id: ready_queue
minutes: 13
summary: Give each task a waker that puts its id in a queue, so the executor polls only tasks that asked for it.
concepts: Wake, Waker, executor, mpsc, scheduling

Chapter 21 polled one future by hand. An executor owns many tasks and must know which of them can make progress. Give every task its own waker, and let the waker send the task's id to a channel.

```rust
use std::future::Future;
use std::pin::Pin;
use std::sync::mpsc::{channel, Sender};
use std::sync::{Arc, Mutex};
use std::task::{Context, Poll, Wake, Waker};

struct Notify { id: usize, ready: Mutex<Sender<usize>> }

impl Wake for Notify {
    fn wake(self: Arc<Self>) {
        let _ = self.ready.lock().unwrap().send(self.id);
    }
}

struct Yield(bool);

impl Future for Yield {
    type Output = ();

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<()> {
        if self.0 { return Poll::Ready(()); }
        self.0 = true;
        cx.waker().wake_by_ref();
        Poll::Pending
    }
}

async fn job(name: &str, turns: usize, log: &Mutex<Vec<String>>) {
    for turn in 0..turns {
        log.lock().unwrap().push(format!("{name}{turn}"));
        Yield(false).await;
    }
}

fn main() {
    let log = Mutex::new(Vec::new());
    let mut tasks = [Box::pin(job("a", 2, &log)), Box::pin(job("b", 1, &log))];

    let (tx, rx) = channel();
    let wakers: Vec<Waker> = (0..2).map(|id| {
        Waker::from(Arc::new(Notify { id, ready: Mutex::new(tx.clone()) }))
    }).collect();
    tx.send(0).unwrap();
    tx.send(1).unwrap();

    let mut polls = 0;
    while let Ok(id) = rx.try_recv() {
        polls += 1;
        let mut cx = Context::from_waker(&wakers[id]);
        let _ = tasks[id].as_mut().poll(&mut cx);
    }
    assert_eq!(polls, 5);
    assert_eq!(*log.lock().unwrap(), ["a0", "b0", "a1"]);
}
```

| Poll | Task | Result | Queue afterward |
|---|---|---|---|
| 1 | a | logs `a0`, wakes itself | b, a |
| 2 | b | logs `b0`, wakes itself | a, b |
| 3 | a | logs `a1`, wakes itself | b, a |
| 4 | b | ready | a |
| 5 | a | ready | empty |

The initial two sends matter. A future does nothing until its first poll, so every task must enter the queue once without a wakeup.

This loop stops when the queue is empty. That is correct here only because each task wakes itself during `poll`. A task waiting for a timer or a socket is woken later by another thread. An executor for such tasks has to sleep on the queue until all tasks are complete.

A waker may be called several times and may outlive its task. This loop would then poll a finished future, which is a bug. `async` blocks panic if polled after completion.

## Write a single-threaded executor
id: run_tasks
summary: Run many futures to completion, polling only woken tasks and sleeping when none is ready.
difficulty: hard
minutes: 45
concepts: executor, Waker, Condvar, Pin, Future

Implement `run`. Poll the futures on the calling thread and return their outputs in input order.

- Poll every task once at the start, in input order. After that, poll a task only if it was woken.
- Several wakeups before the next poll of a task cause one poll. A wakeup that arrives during a poll must cause another one.
- When no task is ready, block the thread without using CPU time. Other threads can call the wakers.
- Ignore wakeups for finished tasks.

`Task<T>` is `Pin<Box<dyn Future<Output = T>>>`. The futures need not be `Send`, but every waker must be. The grader counts the polls of each task and checks that `run` wakes promptly when another thread calls a waker.

### Hints
- Share a queue of ready ids and a flag per task between the executor and the wakers. Protect them with one Mutex and signal a Condvar.
- The flag means "already in the queue". Clear it when you take the id out, before you poll.
- Store tasks as Option<Task<T>> and take the task out when it finishes.

### Starter
```rust
use std::future::Future;
use std::pin::Pin;

type Task<T> = Pin<Box<dyn Future<Output = T>>>;

fn run<T>(tasks: Vec<Task<T>>) -> Vec<T> {
    todo!()
}
```

### Solution
```rust
use std::collections::VecDeque;
use std::future::Future;
use std::pin::Pin;
use std::sync::{Arc, Condvar, Mutex};
use std::task::{Context, Poll, Wake, Waker};

type Task<T> = Pin<Box<dyn Future<Output = T>>>;

struct Ready { state: Mutex<(VecDeque<usize>, Vec<bool>)>, changed: Condvar }

impl Ready {
    fn push(&self, id: usize) {
        let mut state = self.state.lock().unwrap();
        if !state.1[id] {
            state.1[id] = true;
            state.0.push_back(id);
            self.changed.notify_one();
        }
    }

    fn pop(&self) -> usize {
        let state = self.state.lock().unwrap();
        let mut state = self.changed.wait_while(state, |s| s.0.is_empty()).unwrap();
        let id = state.0.pop_front().unwrap();
        state.1[id] = false;
        id
    }
}

struct Notify { id: usize, ready: Arc<Ready> }

impl Wake for Notify {
    fn wake(self: Arc<Self>) {
        self.ready.push(self.id);
    }
}

fn run<T>(tasks: Vec<Task<T>>) -> Vec<T> {
    let n = tasks.len();
    let ready = Arc::new(Ready {
        state: Mutex::new((VecDeque::new(), vec![false; n])),
        changed: Condvar::new(),
    });
    let wakers: Vec<Waker> = (0..n)
        .map(|id| Waker::from(Arc::new(Notify { id, ready: Arc::clone(&ready) })))
        .collect();
    let mut tasks: Vec<Option<Task<T>>> = tasks.into_iter().map(Some).collect();
    let mut outputs: Vec<Option<T>> = (0..n).map(|_| None).collect();
    (0..n).for_each(|id| ready.push(id));

    let mut left = n;
    while left > 0 {
        let id = ready.pop();
        if let Some(task) = &mut tasks[id] {
            if let Poll::Ready(value) = task.as_mut().poll(&mut Context::from_waker(&wakers[id])) {
                outputs[id] = Some(value);
                tasks[id] = None;
                left -= 1;
            }
        }
    }
    outputs.into_iter().map(Option::unwrap).collect()
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

# Each task is a list of steps: "self" wakes itself, "twice" wakes itself twice,
# "thread" is woken by another thread after 40 ms.


def reference(tasks):
    return [f"task {i} polls {len(steps) + 1}" for i, steps in enumerate(tasks)]


def cases():
    rows = [
        [],
        [[]],
        [["self"], [], ["self", "self", "self"]],
        [["twice"], ["twice", "twice"], ["self"]],
        [["thread"]],
        [["thread", "self"], ["twice"], ["thread", "thread"]],
        [["late"], ["thread"]],
        [["twice", "thread"], ["self", "twice", "thread"]],
        [["thread"]] * 20,
        [["self"] * (i % 7) for i in range(300)],
    ]
    return [{"tasks": r} for r in rows]


def build():
    return Problem(slug="run_tasks", title="Write a single-threaded executor", difficulty="hard",
                   summary="executor, Waker, Condvar, Pin, Future", params=['tasks'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

/// Run `work` on its own thread and fail the case if it takes longer than `seconds`.
/// After one case ran out of time the others get 2 seconds, so the learner sees every result.
fn guarded<T: Send + 'static>(seconds: u64, late: &str, work: impl FnOnce() -> T + Send + 'static) -> T {
    static LATE: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
    let seconds = if LATE.load(std::sync::atomic::Ordering::SeqCst) { 2 } else { seconds };
    let (tx, rx) = std::sync::mpsc::channel();
    std::thread::spawn(move || {
        let _ = tx.send(std::panic::catch_unwind(std::panic::AssertUnwindSafe(work)));
    });
    match rx.recv_timeout(std::time::Duration::from_secs(seconds)) {
        Ok(Ok(value)) => value,
        Ok(Err(cause)) => match (cause.downcast_ref::<String>(), cause.downcast_ref::<&str>()) {
            (Some(text), _) => panic!("{text}"),
            (_, Some(text)) => panic!("{text}"),
            _ => panic!("the solution panicked"),
        },
        Err(_) => {
            LATE.store(true, std::sync::atomic::Ordering::SeqCst);
            panic!("{late}")
        }
    }
}
struct Script { id: usize, steps: Vec<String>, at: usize, woken: std::sync::Arc<std::sync::atomic::AtomicBool>, not_send: std::rc::Rc<()> }

impl std::future::Future for Script {
    type Output = String;

    fn poll(mut self: std::pin::Pin<&mut Self>, cx: &mut std::task::Context<'_>) -> std::task::Poll<String> {
        use std::sync::atomic::Ordering::SeqCst;
        if self.at > self.steps.len() { panic!("task {} was polled after it finished", self.id); }
        if self.at > 0 && !self.woken.swap(false, SeqCst) { panic!("task {} was polled without a wakeup", self.id); }
        let step = self.steps.get(self.at).cloned();
        self.at += 1;
        let waker = cx.waker().clone();
        let woken = self.woken.clone();
        let wake = move |ms: u64, times: usize| {
            if ms > 0 { std::thread::sleep(std::time::Duration::from_millis(ms)); }
            woken.store(true, SeqCst);
            for _ in 0..times { waker.wake_by_ref(); }
        };
        match step.as_deref() {
            None => return std::task::Poll::Ready(format!("task {} polls {}", self.id, self.at)),
            Some("self") => wake(0, 1),
            Some("twice") => wake(0, 2),
            Some("thread") => { std::thread::spawn(move || wake(40, 1)); }
            // One wakeup now and another after this task has finished.
            _ => {
                let later = cx.waker().clone();
                std::thread::spawn(move || {
                    std::thread::sleep(std::time::Duration::from_millis(15));
                    later.wake();
                });
                wake(0, 1);
            }
        }
        std::task::Poll::Pending
    }
}

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let tasks: Vec<Vec<String>> = gym_io::arg(args, 0);
        gym_io::timed(move || guarded(10, "run did not finish: a wakeup was lost", move || {
            let tasks: Vec<Task<String>> = tasks.into_iter().enumerate().map(|(id, steps)| {
                Box::pin(Script { id, steps, at: 0, woken: Default::default(), not_send: std::rc::Rc::new(()) }) as Task<String>
            }).collect();
            run(tasks)
        }))
    }));
}
```

### Editorial
The queue holds the ids that need a poll, and the flags keep each id in it at most once. `pop` clears the flag before the poll starts. If the task wakes itself during that poll, the flag is false, so the id goes back into the queue. Clearing it after the poll would discard that wakeup and hang.

`pop` sleeps on the condvar while the queue is empty. A waker called from another thread takes the same mutex, so it cannot slip in between the check and the sleep.

A late wakeup for a finished task still enters the queue. `tasks[id]` is `None` by then, so the loop moves on. The wakers hold an `Arc` to the queue and can safely outlive the call to `run`.

Tokio's current-thread runtime follows the same outline. It adds timers and I/O events as further sources of wakeups, plus a way to spawn tasks from inside a task.

```rust
use std::collections::VecDeque;
use std::future::Future;
use std::pin::Pin;
use std::sync::{Arc, Condvar, Mutex};
use std::task::{Context, Poll, Wake, Waker};

type Task<T> = Pin<Box<dyn Future<Output = T>>>;

struct Ready { state: Mutex<(VecDeque<usize>, Vec<bool>)>, changed: Condvar }

impl Ready {
    fn push(&self, id: usize) {
        let mut state = self.state.lock().unwrap();
        if !state.1[id] {
            state.1[id] = true;
            state.0.push_back(id);
            self.changed.notify_one();
        }
    }

    fn pop(&self) -> usize {
        let state = self.state.lock().unwrap();
        let mut state = self.changed.wait_while(state, |s| s.0.is_empty()).unwrap();
        let id = state.0.pop_front().unwrap();
        state.1[id] = false;
        id
    }
}

struct Notify { id: usize, ready: Arc<Ready> }

impl Wake for Notify {
    fn wake(self: Arc<Self>) {
        self.ready.push(self.id);
    }
}

fn run<T>(tasks: Vec<Task<T>>) -> Vec<T> {
    let n = tasks.len();
    let ready = Arc::new(Ready {
        state: Mutex::new((VecDeque::new(), vec![false; n])),
        changed: Condvar::new(),
    });
    let wakers: Vec<Waker> = (0..n)
        .map(|id| Waker::from(Arc::new(Notify { id, ready: Arc::clone(&ready) })))
        .collect();
    let mut tasks: Vec<Option<Task<T>>> = tasks.into_iter().map(Some).collect();
    let mut outputs: Vec<Option<T>> = (0..n).map(|_| None).collect();
    (0..n).for_each(|id| ready.push(id));

    let mut left = n;
    while left > 0 {
        let id = ready.pop();
        if let Some(task) = &mut tasks[id] {
            if let Poll::Ready(value) = task.as_mut().poll(&mut Context::from_waker(&wakers[id])) {
                outputs[id] = Some(value);
                tasks[id] = None;
                left -= 1;
            }
        }
    }
    outputs.into_iter().map(Option::unwrap).collect()
}
```

## Poll two futures from one
id: join_two
minutes: 11
summary: Write a future that owns other futures, polls each until it completes and stores early results.
concepts: join, Future, Pin, Option, combinators

```rust
use std::future::{ready, Future};
use std::pin::Pin;
use std::sync::Arc;
use std::task::{Context, Poll, Wake, Waker};

type Part = Pin<Box<dyn Future<Output = u32>>>;

struct Join { parts: [Part; 2], done: [Option<u32>; 2] }

impl Future for Join {
    type Output = (u32, u32);

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<(u32, u32)> {
        let this = &mut *self;
        for (part, slot) in this.parts.iter_mut().zip(&mut this.done) {
            if slot.is_none() {
                if let Poll::Ready(value) = part.as_mut().poll(cx) {
                    *slot = Some(value);
                }
            }
        }
        match this.done {
            [Some(a), Some(b)] => Poll::Ready((a, b)),
            _ => Poll::Pending,
        }
    }
}

struct Later(u32);

impl Future for Later {
    type Output = u32;

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<u32> {
        if self.0 == 0 { return Poll::Ready(7); }
        self.0 -= 1;
        cx.waker().wake_by_ref();
        Poll::Pending
    }
}

struct Noop;
impl Wake for Noop { fn wake(self: Arc<Self>) {} }

fn main() {
    let waker = Waker::from(Arc::new(Noop));
    let mut cx = Context::from_waker(&waker);
    let mut both = Box::pin(Join {
        parts: [Box::pin(Later(1)), Box::pin(ready(5))],
        done: [None, None],
    });
    assert_eq!(both.as_mut().poll(&mut cx), Poll::Pending);
    assert_eq!(both.done, [None, Some(5)]);
    assert_eq!(both.as_mut().poll(&mut cx), Poll::Ready((7, 5)));
}
```

The first poll finishes the second part and saves its value. The next poll skips that part, because polling a completed future is not allowed. Both parts receive the same context, so a wakeup from either one makes the executor poll the whole `Join`.

`a.await; b.await` would start `b` only after `a` had finished. `Join` starts both during its first poll, so their waiting times overlap. No threads are involved.

`&mut *self` turns the pinned reference into an ordinary `&mut Join`. This works because every field is `Unpin`. Borrowing `this.parts` and `this.done` separately is then allowed, while two borrows through `self` would each go through `DerefMut` and conflict.

`Pending` must come with a promise that someone will call the waker. Here an unfinished part made that promise when it returned `Pending`. A combinator that returns `Pending` without having polled an unfinished part breaks it.

## Limit how many futures run at once
id: join_limit
summary: Run a list of futures with a concurrency limit and return the outputs in input order.
difficulty: hard
minutes: 40
concepts: Future, concurrency limit, Pin, wakeups, VecDeque

A crawler has 10,000 URLs to fetch but may open only 50 connections. Implement `join_limit(futures, limit)`, which returns a future that yields all outputs in input order. `limit` is at least 1.

- Start futures in input order. A future starts with its first poll.
- At most `limit` futures are started and unfinished at any time.
- When one finishes, start the next during the same poll of `JoinLimit`.
- Never poll a finished future. Finish without a wakeup if the list is empty.

The grader's executor polls `JoinLimit` only after a wakeup and reports a lost one. Some futures complete on their first poll, including long runs of them.

### Hints
- Keep three things: the futures not started yet, the active ones with their indices, and a Vec<Option<T>> for outputs.
- First poll the active futures and drop those that finish. Then start new ones while there is room.
- A new future must be polled right away. If you only store it and return Pending, nothing will ever wake it.

### Starter
```rust
use std::future::Future;
use std::pin::Pin;
use std::task::{Context, Poll};

type Task<T> = Pin<Box<dyn Future<Output = T>>>;

struct JoinLimit<T> {
    outputs: Vec<Option<T>>,
}

fn join_limit<T>(futures: Vec<Task<T>>, limit: usize) -> JoinLimit<T> {
    todo!()
}

impl<T: Unpin> Future for JoinLimit<T> {
    type Output = Vec<T>;

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Vec<T>> {
        todo!()
    }
}
```

### Solution
```rust
use std::future::Future;
use std::pin::Pin;
use std::task::{Context, Poll};

type Task<T> = Pin<Box<dyn Future<Output = T>>>;

struct JoinLimit<T> {
    waiting: std::iter::Enumerate<std::vec::IntoIter<Task<T>>>,
    active: Vec<(usize, Task<T>)>,
    outputs: Vec<Option<T>>,
    limit: usize,
}

fn join_limit<T>(futures: Vec<Task<T>>, limit: usize) -> JoinLimit<T> {
    JoinLimit {
        outputs: futures.iter().map(|_| None).collect(),
        waiting: futures.into_iter().enumerate(),
        active: Vec::new(),
        limit,
    }
}

impl<T: Unpin> Future for JoinLimit<T> {
    type Output = Vec<T>;

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Vec<T>> {
        let this = &mut *self;
        let outputs = &mut this.outputs;
        this.active.retain_mut(|(i, task)| match task.as_mut().poll(cx) {
            Poll::Ready(value) => { outputs[*i] = Some(value); false }
            Poll::Pending => true,
        });
        while this.active.len() < this.limit {
            let (i, mut task) = match this.waiting.next() {
                Some(next) => next,
                None => break,
            };
            match task.as_mut().poll(cx) {
                Poll::Ready(value) => this.outputs[i] = Some(value),
                Poll::Pending => this.active.push((i, task)),
            }
        }
        if this.active.is_empty() {
            return Poll::Ready(this.outputs.iter_mut().map(|v| v.take().unwrap()).collect());
        }
        Poll::Pending
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(turns, limit):
    """Item i returns Pending turns[i] times before it completes."""
    pending = [t for t in turns if t]
    return [" ".join(str(i * 10) for i in range(len(turns))), "started in order",
            "full" if len(pending) == len(turns) else "within limit"]


def cases():
    rows = [
        ([], 3), ([0], 1), ([2], 5), ([1, 1, 1], 1), ([3, 1, 2, 1, 4], 2), ([1, 2, 3], 9),
        ([0, 0, 0, 0], 2), ([2, 0, 0, 0, 1], 2), ([0, 3, 0, 0, 1, 0], 1),
        ([1 + i * i % 7 for i in range(60)], 8), ([i % 3 for i in range(200)], 5), ([0] * 20_000, 1),
    ]
    return [{"turns": t, "limit": n} for t, n in rows]


def build():
    return Problem(slug="join_limit", title="Limit how many futures run at once", difficulty="hard",
                   summary="Future, concurrency limit, Pin, wakeups, VecDeque", params=['turns', 'limit'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

/// Run `work` on its own thread and fail the case if it takes longer than `seconds`.
/// After one case ran out of time the others get 2 seconds, so the learner sees every result.
fn guarded<T: Send + 'static>(seconds: u64, late: &str, work: impl FnOnce() -> T + Send + 'static) -> T {
    static LATE: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
    let seconds = if LATE.load(std::sync::atomic::Ordering::SeqCst) { 2 } else { seconds };
    let (tx, rx) = std::sync::mpsc::channel();
    std::thread::spawn(move || {
        let _ = tx.send(std::panic::catch_unwind(std::panic::AssertUnwindSafe(work)));
    });
    match rx.recv_timeout(std::time::Duration::from_secs(seconds)) {
        Ok(Ok(value)) => value,
        Ok(Err(cause)) => match (cause.downcast_ref::<String>(), cause.downcast_ref::<&str>()) {
            (Some(text), _) => panic!("{text}"),
            (_, Some(text)) => panic!("{text}"),
            _ => panic!("the solution panicked"),
        },
        Err(_) => {
            LATE.store(true, std::sync::atomic::Ordering::SeqCst);
            panic!("{late}")
        }
    }
}
#[derive(Default)]
struct Seen { active: usize, peak: usize, starts: Vec<usize> }

struct Item { id: usize, left: usize, state: u8, seen: std::rc::Rc<std::cell::RefCell<Seen>> }

impl std::future::Future for Item {
    type Output = usize;

    fn poll(mut self: std::pin::Pin<&mut Self>, cx: &mut std::task::Context<'_>) -> std::task::Poll<usize> {
        let log = self.seen.clone();
        let mut log = log.borrow_mut();
        if self.state == 2 { panic!("future {} was polled after it finished", self.id); }
        if self.state == 0 {
            self.state = 1;
            log.starts.push(self.id);
            log.active += 1;
            log.peak = log.peak.max(log.active);
        }
        if self.left == 0 {
            self.state = 2;
            log.active -= 1;
            return std::task::Poll::Ready(self.id * 10);
        }
        self.left -= 1;
        cx.waker().wake_by_ref();
        std::task::Poll::Pending
    }
}

struct Flag(std::sync::atomic::AtomicBool);
impl std::task::Wake for Flag {
    fn wake(self: std::sync::Arc<Self>) { self.0.store(true, std::sync::atomic::Ordering::SeqCst); }
}

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let turns: Vec<usize> = gym_io::arg(args, 0);
        let limit: usize = gym_io::arg(args, 1);
        gym_io::timed(move || guarded(10, "the future did not finish", move || {
            let seen = std::rc::Rc::new(std::cell::RefCell::new(Seen::default()));
            let n = turns.len();
            let all_wait = turns.iter().all(|&t| t > 0);
            let items: Vec<Task<usize>> = turns.into_iter().enumerate().map(|(id, left)| {
                Box::pin(Item { id, left, state: 0, seen: seen.clone() }) as Task<usize>
            }).collect();
            let mut all = Box::pin(join_limit(items, limit));
            if !seen.borrow().starts.is_empty() { panic!("a future was polled before JoinLimit was"); }
            let flag = std::sync::Arc::new(Flag(true.into()));
            let waker = std::task::Waker::from(flag.clone());
            let mut cx = std::task::Context::from_waker(&waker);
            let values = loop {
                if !flag.0.swap(false, std::sync::atomic::Ordering::SeqCst) {
                    panic!("lost wakeup: JoinLimit returned Pending but no active future will wake it");
                }
                if let std::task::Poll::Ready(values) = std::future::Future::poll(all.as_mut(), &mut cx) { break values; }
            };
            let seen = seen.borrow();
            let values: Vec<String> = values.iter().map(|v| v.to_string()).collect();
            let ordered = seen.starts.iter().copied().eq(0..n);
            let load = if seen.peak > limit { format!("{} active, limit {limit}", seen.peak) }
                else if !all_wait { "within limit".into() }
                else if seen.peak == limit.min(n) { "full".into() }
                else { format!("only {} active", seen.peak) };
            vec![values.join(" "), if ordered { "started in order" } else { "started out of order" }.into(), load]
        }))
    }));
}
```

### Editorial
`JoinLimit` can return `Pending` only when `active` is nonempty. Every active future has been polled with the current context and has promised a wakeup, so the combined future inherits that promise.

The start loop polls each new future immediately. If it finishes at once, the loop starts the next one. A run of 20,000 futures that are ready immediately completes in a single poll without recursion.

Each poll visits every active future, although usually only one of them was woken. With a limit of 50 that is cheap. `FuturesUnordered` from the futures crate gives each child its own waker, as `run_tasks` does, and scales to thousands of active futures.

```rust
use std::future::Future;
use std::pin::Pin;
use std::task::{Context, Poll};

type Task<T> = Pin<Box<dyn Future<Output = T>>>;

struct JoinLimit<T> {
    waiting: std::iter::Enumerate<std::vec::IntoIter<Task<T>>>,
    active: Vec<(usize, Task<T>)>,
    outputs: Vec<Option<T>>,
    limit: usize,
}

fn join_limit<T>(futures: Vec<Task<T>>, limit: usize) -> JoinLimit<T> {
    JoinLimit {
        outputs: futures.iter().map(|_| None).collect(),
        waiting: futures.into_iter().enumerate(),
        active: Vec::new(),
        limit,
    }
}

impl<T: Unpin> Future for JoinLimit<T> {
    type Output = Vec<T>;

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Vec<T>> {
        let this = &mut *self;
        let outputs = &mut this.outputs;
        this.active.retain_mut(|(i, task)| match task.as_mut().poll(cx) {
            Poll::Ready(value) => { outputs[*i] = Some(value); false }
            Poll::Pending => true,
        });
        while this.active.len() < this.limit {
            let (i, mut task) = match this.waiting.next() {
                Some(next) => next,
                None => break,
            };
            match task.as_mut().poll(cx) {
                Poll::Ready(value) => this.outputs[i] = Some(value),
                Poll::Pending => this.active.push((i, task)),
            }
        }
        if this.active.is_empty() {
            return Poll::Ready(this.outputs.iter_mut().map(|v| v.take().unwrap()).collect());
        }
        Poll::Pending
    }
}
```

# 26 · Unsafe Rust behind a safe interface
Track which memory is initialized, state the reason each unsafe block is sound and call a C function.

## Store a value that may be uninitialized
id: maybe_uninit
minutes: 13
summary: Use MaybeUninit with a flag that records whether a value exists, and drop the value exactly once.
concepts: unsafe, MaybeUninit, SAFETY, Drop, invariants

`Option<T>` stores a value and a tag. Collections cannot afford a tag per element, so `Vec<T>` keeps one length and leaves the unused capacity uninitialized. This single slot shows the same technique at the smallest size.

```rust
use std::mem::MaybeUninit;

struct Slot<T> {
    full: bool, // true exactly when `value` is initialized
    value: MaybeUninit<T>,
}

impl<T> Slot<T> {
    fn new() -> Self {
        Self { full: false, value: MaybeUninit::uninit() }
    }

    fn put(&mut self, value: T) -> Option<T> {
        let old = self.take();
        self.value.write(value);
        self.full = true;
        old
    }

    fn take(&mut self) -> Option<T> {
        if !self.full {
            return None;
        }
        self.full = false;
        // SAFETY: `full` was true, so the value is initialized. Clearing the
        // flag first means nothing will read or drop these bytes again.
        Some(unsafe { self.value.assume_init_read() })
    }

    fn get(&self) -> Option<&T> {
        // SAFETY: the value is initialized whenever `full` is true.
        self.full.then(|| unsafe { self.value.assume_init_ref() })
    }
}

impl<T> Drop for Slot<T> {
    fn drop(&mut self) {
        self.take();
    }
}

fn main() {
    let mut slot = Slot::new();
    assert_eq!(slot.get(), None);
    assert_eq!(slot.put(String::from("a")), None);
    assert_eq!(slot.put(String::from("b")), Some("a".into()));
    assert_eq!(slot.get().map(String::as_str), Some("b"));
    assert_eq!(slot.take(), Some("b".into()));
    assert_eq!(slot.take(), None);
}
```

`assume_init_read` copies the bytes out and leaves them in place. After the call two copies of the same `String` exist, both pointing at one heap buffer. Only one may be used. Clearing `full` retires the copy in the slot.

`MaybeUninit<T>` never drops its contents. Without the `Drop` implementation a slot that still holds a string would leak it. Leaking is safe in Rust's sense. Dropping the same string twice is undefined behavior.

The comment on `full` states the invariant, and each `SAFETY` comment refers to it. The fields are private, so only the code in this module can break it. That is the usual shape of sound unsafe code: a small module with one invariant and a safe interface.

An `unsafe` block turns off no checks for ordinary references. It permits a few extra operations and makes you responsible for their rules. [Miri](https://github.com/rust-lang/miri) runs a program in an interpreter that detects many violations. With a nightly toolchain, use `cargo +nightly miri run`.

## Build a vector without heap allocation
id: inline_vec
summary: Implement a fixed-capacity vector on MaybeUninit that drops every element exactly once.
difficulty: hard
minutes: 45
concepts: unsafe, MaybeUninit, ptr::copy, Drop, slices

Real-time and embedded code often needs a list that never allocates. Implement `InlineVec<T, N>`, which stores up to `N` elements inside the struct.

- `push` returns `Err(value)` when the vector is full.
- `pop` removes the last element.
- `remove(i)` returns the element at `i` and shifts the later ones left by one. Return `None` if `i` is out of range.
- `as_slice` returns the elements in order as one contiguous slice.
- Dropping the vector drops the remaining elements once each. A removed element belongs to the caller.

`T` has no `Copy`, `Clone` or `Default` bound. Write a `SAFETY` comment for each unsafe block. The grader counts drops per element and checks that the storage is inside the struct. The struct definition stays as given.

### Hints
- The invariant is that items[..len] is initialized and items[len..] is not.
- An array of MaybeUninit<T> has the same layout as [T; N], so a pointer to it can be cast to *const T.
- In remove, read the element first and then move the tail with std::ptr::copy, which allows overlapping ranges.

### Starter
```rust
use std::mem::MaybeUninit;

struct InlineVec<T, const N: usize> {
    len: usize,
    items: [MaybeUninit<T>; N],
}

impl<T, const N: usize> InlineVec<T, N> {
    fn new() -> Self {
        Self { len: 0, items: std::array::from_fn(|_| MaybeUninit::uninit()) }
    }

    fn push(&mut self, value: T) -> Result<(), T> {
        Err(value)
    }

    fn pop(&mut self) -> Option<T> {
        None
    }

    fn remove(&mut self, i: usize) -> Option<T> {
        None
    }

    fn as_slice(&self) -> &[T] {
        &[]
    }
}
```

### Solution
```rust
use std::mem::MaybeUninit;

// Invariant: items[..len] is initialized and items[len..] is not.
struct InlineVec<T, const N: usize> {
    len: usize,
    items: [MaybeUninit<T>; N],
}

impl<T, const N: usize> InlineVec<T, N> {
    fn new() -> Self {
        Self { len: 0, items: std::array::from_fn(|_| MaybeUninit::uninit()) }
    }

    fn push(&mut self, value: T) -> Result<(), T> {
        if self.len == N {
            return Err(value);
        }
        self.items[self.len].write(value);
        self.len += 1;
        Ok(())
    }

    fn pop(&mut self) -> Option<T> {
        self.remove(self.len.checked_sub(1)?)
    }

    fn remove(&mut self, i: usize) -> Option<T> {
        if i >= self.len {
            return None;
        }
        self.len -= 1;
        // SAFETY: i was below the old length, so items[i] is initialized. The
        // copy covers items[i + 1..=len], which is initialized and in bounds.
        // Afterwards items[len] is a stale copy that the shorter length excludes.
        unsafe {
            let value = self.items[i].assume_init_read();
            let at = self.items.as_mut_ptr().add(i);
            std::ptr::copy(at.add(1), at, self.len - i);
            Some(value)
        }
    }

    fn as_slice(&self) -> &[T] {
        // SAFETY: the first len items are initialized, contiguous and have the
        // layout of T. The borrow of self prevents changes while the slice lives.
        unsafe { std::slice::from_raw_parts(self.items.as_ptr().cast::<T>(), self.len) }
    }
}

impl<T, const N: usize> Drop for InlineVec<T, N> {
    fn drop(&mut self) {
        while self.pop().is_some() {}
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(size, ops):
    items, out, made = [], [], 0
    for op, i in ops:
        if op == "push":
            if len(items) == size:
                out.append(f"full {made}")
            else:
                items.append(made)
                out.append("ok")
            made += 1
        elif op == "pop":
            out.append(str(items.pop()) if items else "none")
        else:
            out.append(str(items.pop(i)) if i < len(items) else "none")
        out[-1] += " " + str(items).replace(" ", "")
    return out + ["stored inline", "each dropped once"]


def cases():
    push, pop = ["push", 0], ["pop", 0]
    def remove(i): return ["remove", i]
    mixed, state = [], 11
    for _ in range(200):
        state = state * 48271 % 2147483647
        mixed.append([push, push, push, pop, remove(state // 9 % 9)][state % 5])
    rows = [
        (4, []),
        (4, [push, push, push]),
        (4, [push, push, pop, pop, pop]),
        (4, [push] * 5 + [pop, push]),
        (4, [push] * 4 + [remove(0), remove(2), remove(2), remove(1), remove(0), remove(0)]),
        (4, [push, push, push, remove(1), push, push, remove(3)]),
        (0, [push, pop, remove(0)]),
        (1, [push, remove(1), remove(0), push, push]),
        (8, mixed),
    ]
    return [{"size": s, "ops": ops} for s, ops in rows]


def build():
    return Problem(slug="inline_vec", title="Build a vector without heap allocation", difficulty="hard",
                   summary="unsafe, MaybeUninit, ptr::copy, Drop, slices", params=['size', 'ops'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

thread_local! { static DROPS: std::cell::RefCell<Vec<usize>> = Default::default(); }

struct Token(usize);

impl Token {
    fn new() -> Self {
        DROPS.with(|d| { d.borrow_mut().push(0); Token(d.borrow().len() - 1) })
    }
}

impl Drop for Token {
    fn drop(&mut self) {
        DROPS.with(|d| match d.borrow_mut().get_mut(self.0) {
            Some(count) => *count += 1,
            None => panic!("dropped an uninitialized element"),
        });
    }
}

fn check<const N: usize>(ops: &[(String, usize)]) -> Vec<String> {
    DROPS.with(|d| d.borrow_mut().clear());
    let mut out = Vec::new();
    {
        let mut items = InlineVec::<Token, N>::new();
        for (op, i) in ops {
            let answer = match op.as_str() {
                "push" => items.push(Token::new()).map_or_else(|t| format!("full {}", t.0), |_| "ok".into()),
                "pop" => items.pop().map_or("none".into(), |t| t.0.to_string()),
                _ => items.remove(*i).map_or("none".into(), |t| t.0.to_string()),
            };
            let ids: Vec<_> = items.as_slice().iter().map(|t| t.0.to_string()).collect();
            out.push(format!("{answer} [{}]", ids.join(",")));
        }
    }
    let inline = std::mem::size_of::<InlineVec<[u64; 4], 8>>() >= 256;
    out.push(if inline { "stored inline" } else { "stored elsewhere" }.into());
    out.push(DROPS.with(|d| {
        let drops = d.borrow();
        match drops.iter().position(|&n| n != 1) {
            Some(id) => format!("element {id} dropped {} times", drops[id]),
            None => "each dropped once".into(),
        }
    }));
    out
}

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let size: usize = gym_io::arg(args, 0);
        let ops: Vec<(String, usize)> = gym_io::arg(args, 1);
        gym_io::timed(move || match size {
            0 => check::<0>(&ops),
            1 => check::<1>(&ops),
            4 => check::<4>(&ops),
            _ => check::<8>(&ops),
        })
    }));
}
```

### Editorial
All the code relies on one invariant. `remove` shortens the vector before it touches memory. If something panicked halfway, the worst result would be a leaked element, never one that is dropped twice.

After the copy, the last old position still holds the bytes of an element that moved left. Those bytes count as uninitialized because they lie beyond `len`, so nothing drops them.

`ptr::copy` behaves like C's `memmove`. `copy_nonoverlapping` would be undefined behavior here, since source and destination overlap whenever the tail has more than one element.

`pop` and `drop` reuse `remove`, which leaves two unsafe blocks to review. The grader detects missing and repeated drops. It cannot prove the absence of undefined behavior, so run your version under Miri as well.

```rust
use std::mem::MaybeUninit;

// Invariant: items[..len] is initialized and items[len..] is not.
struct InlineVec<T, const N: usize> {
    len: usize,
    items: [MaybeUninit<T>; N],
}

impl<T, const N: usize> InlineVec<T, N> {
    fn new() -> Self {
        Self { len: 0, items: std::array::from_fn(|_| MaybeUninit::uninit()) }
    }

    fn push(&mut self, value: T) -> Result<(), T> {
        if self.len == N {
            return Err(value);
        }
        self.items[self.len].write(value);
        self.len += 1;
        Ok(())
    }

    fn pop(&mut self) -> Option<T> {
        self.remove(self.len.checked_sub(1)?)
    }

    fn remove(&mut self, i: usize) -> Option<T> {
        if i >= self.len {
            return None;
        }
        self.len -= 1;
        // SAFETY: i was below the old length, so items[i] is initialized. The
        // copy covers items[i + 1..=len], which is initialized and in bounds.
        // Afterwards items[len] is a stale copy that the shorter length excludes.
        unsafe {
            let value = self.items[i].assume_init_read();
            let at = self.items.as_mut_ptr().add(i);
            std::ptr::copy(at.add(1), at, self.len - i);
            Some(value)
        }
    }

    fn as_slice(&self) -> &[T] {
        // SAFETY: the first len items are initialized, contiguous and have the
        // layout of T. The borrow of self prevents changes while the slice lives.
        unsafe { std::slice::from_raw_parts(self.items.as_ptr().cast::<T>(), self.len) }
    }
}

impl<T, const N: usize> Drop for InlineVec<T, N> {
    fn drop(&mut self) {
        while self.pop().is_some() {}
    }
}
```

## Call a C function
id: call_c
minutes: 9
summary: Declare a C function, pass it a valid pointer and wrap the call in a safe Rust function.
concepts: FFI, extern "C", CString, CStr, raw pointers

```rust
use std::ffi::{CStr, CString};
use std::os::raw::{c_char, c_int};

extern "C" {
    fn atoi(text: *const c_char) -> c_int;
    fn getenv(name: *const c_char) -> *const c_char;
}

fn parse_prefix(text: &str) -> Option<i32> {
    let text = CString::new(text).ok()?;
    // SAFETY: the pointer refers to a string that ends in a zero byte and
    // stays alive until the end of this function.
    Some(unsafe { atoi(text.as_ptr()) })
}

fn main() {
    assert_eq!(parse_prefix("42 apples"), Some(42));
    assert_eq!(parse_prefix("4\u{0}2"), None);

    // SAFETY: the name is a valid C string. A nonnull result points to a C
    // string, and this program never changes its environment.
    let path = unsafe {
        let found = getenv(b"PATH\0".as_ptr().cast());
        if found.is_null() { None } else { Some(CStr::from_ptr(found).to_owned()) }
    };
    assert_eq!(path.is_some(), std::env::var_os("PATH").is_some());
}
```

The compiler believes the declaration. If you write the wrong argument type, the program still builds and the call misbehaves. Tools such as `bindgen` generate declarations from C headers to avoid that.

A Rust `&str` stores a length, and C expects a zero byte at the end. `CString::new` copies the text and appends the zero. It returns an error if the text already contains one, because C would see a shorter string.

`CString::new(text).unwrap().as_ptr()` on its own line is a classic bug. The temporary `CString` is dropped at the end of the statement and leaves a dangling pointer. Bind the string to a variable that outlives the call.

`CStr::from_ptr` borrows memory owned by C, and `to_owned` copies it. Always find out who frees a returned pointer. Here the environment owns it, so Rust must not free it.

# 27 · Parsers that borrow and rarely allocate
Return slices of the input buffer, wait for incomplete input and measure how often a loop allocates.

## Parse a message that may be incomplete
id: partial_input
minutes: 11
summary: Distinguish incomplete input from invalid input and return slices that borrow from the buffer.
concepts: zero-copy, lifetimes, byte slices, incremental parsing

A network buffer can end in the middle of a message. The parser then needs a third answer besides success and failure. This one reads commands such as `SET color blue` that end with a newline.

```rust
#[derive(Debug, PartialEq)]
struct Command<'a> { name: &'a str, args: Vec<&'a str>, len: usize }

fn parse(buf: &[u8]) -> Result<Option<Command<'_>>, &'static str> {
    let end = match buf.iter().position(|&b| b == b'\n') {
        Some(end) => end,
        None if buf.len() > 64 => return Err("line too long"),
        None => return Ok(None),
    };
    let line = std::str::from_utf8(&buf[..end]).map_err(|_| "not UTF-8")?;
    let mut words = line.split(' ');
    let name = words.next().filter(|w| !w.is_empty()).ok_or("no command")?;
    Ok(Some(Command { name, args: words.collect(), len: end + 1 }))
}

fn main() {
    let mut buf = b"SET color bl".to_vec();
    assert_eq!(parse(&buf), Ok(None));

    buf.extend_from_slice(b"ue\nGET co");
    let command = parse(&buf).unwrap().unwrap();
    assert_eq!((command.name, command.args), ("SET", vec!["color", "blue"]));

    let used = command.len;
    buf.drain(..used);
    assert_eq!(buf, b"GET co");
    assert_eq!(parse(&buf), Ok(None));
    assert_eq!(parse(&[b'x'; 65]), Err("line too long"));
}
```

`Ok(None)` tells the caller to read more bytes and try again. `len` says how many bytes the message used, so the caller can remove them and keep the start of the next message.

The strings in `Command` point into `buf`. The compiler therefore rejects `buf.drain(..)` while `command.name` is still needed. Copying `len` into `used` ends the borrow first. Copy the fields too if the command must outlive the buffer.

Without the length check, a client that never sends a newline could make the buffer grow until memory runs out. Every parser of untrusted input needs such a limit for its incomplete state.

`position` starts again from the first byte on every attempt. For small limits that is fine. A parser for large messages remembers how far it has already searched.

## Parse an HTTP request head without copying
id: request_head
summary: Parse an HTTP/1.1 request head into borrowed slices and reject ambiguous message lengths.
difficulty: hard
minutes: 45
concepts: zero-copy, byte parsing, HTTP, lifetimes, input limits

Implement `parse_head`. A head is a request line and zero or more header lines, each ending in `\r\n`, followed by an empty line. Bytes after the head belong to the body.

Look for the first `\r\n\r\n`. If the head including those four bytes exceeds 8192 bytes, or there is no terminator in the first 8192 bytes of a longer buffer, return `Err("too large")`. If the terminator is missing from a buffer of up to 8192 bytes, return `Ok(None)`. Report the other errors only for a complete head, in this order.

1. The request line is a method, one space, a target, one space and a version. The method has one or more characters `A` to `Z`. The target starts with `/` and contains only bytes `0x21` to `0x7e`. Otherwise return `Err("request line")`. Return `Err("version")` if the rest is not exactly `HTTP/1.1`.
2. Each header line is a name, a colon and a value. The name has one or more ASCII letters, digits, `-` or `_`. Remove spaces and tabs around the value. The value must not contain the bytes `\r`, `\n` or `\0`. Otherwise return `Err("header")`.
3. Return `Err("ambiguous length")` for more than one `Content-Length` header, or for `Content-Length` together with `Transfer-Encoding`. Compare these names without regard to case.

Two servers that disagree about the length of a body can be tricked into seeing different requests. Rule 3 prevents that attack, called request smuggling.

`len` is the size of the head in bytes. All slices must point into `buf`. The grader checks their addresses.

### Hints
- windows(4) finds the terminator. The header block ends at its first \r\n.
- Split the request line with splitn(3, ' '). The version is whatever remains, so a third space makes it invalid.
- After splitting on \r\n, a lone \r or \n can still be inside a line.

### Starter
```rust
#[derive(Debug)]
struct Head<'a> {
    method: &'a str,
    target: &'a str,
    headers: Vec<(&'a str, &'a [u8])>,
    len: usize,
}

fn parse_head(buf: &[u8]) -> Result<Option<Head<'_>>, &'static str> {
    Ok(None)
}
```

### Solution
```rust
#[derive(Debug)]
struct Head<'a> {
    method: &'a str,
    target: &'a str,
    headers: Vec<(&'a str, &'a [u8])>,
    len: usize,
}

const LIMIT: usize = 8192;

fn split_at_byte(s: &[u8], b: u8) -> Option<(&[u8], &[u8])> {
    let i = s.iter().position(|&x| x == b)?;
    Some((&s[..i], &s[i + 1..]))
}

fn text(s: &[u8], allowed: impl Fn(u8) -> bool) -> Option<&str> {
    if s.is_empty() || !s.iter().all(|&b| allowed(b)) {
        return None;
    }
    std::str::from_utf8(s).ok()
}

fn trim(mut s: &[u8]) -> &[u8] {
    while let [b' ' | b'\t', rest @ ..] = s { s = rest; }
    while let [rest @ .., b' ' | b'\t'] = s { s = rest; }
    s
}

fn request_line(line: &[u8]) -> Option<(&str, &str, &[u8])> {
    let (method, rest) = split_at_byte(line, b' ')?;
    let (target, version) = split_at_byte(rest, b' ')?;
    let method = text(method, |b| b.is_ascii_uppercase())?;
    let target = text(target, |b| b.is_ascii_graphic())?;
    target.starts_with('/').then(|| (method, target, version))
}

fn header(line: &[u8]) -> Option<(&str, &[u8])> {
    let (name, value) = split_at_byte(line, b':')?;
    let name = text(name, |b| b.is_ascii_alphanumeric() || b == b'-' || b == b'_')?;
    if value.iter().any(|b| matches!(b, b'\r' | b'\n' | 0)) {
        return None;
    }
    Some((name, trim(value)))
}

fn parse_head(buf: &[u8]) -> Result<Option<Head<'_>>, &'static str> {
    let window = &buf[..buf.len().min(LIMIT)];
    let end = match window.windows(4).position(|w| w == b"\r\n\r\n") {
        Some(end) => end,
        None if buf.len() > LIMIT => return Err("too large"),
        None => return Ok(None),
    };

    let mut rest = &buf[..end + 2];
    let mut next_line = || {
        let i = rest.windows(2).position(|w| w == b"\r\n")?;
        let line = &rest[..i];
        rest = &rest[i + 2..];
        Some(line)
    };
    let (method, target, version) = next_line().and_then(request_line).ok_or("request line")?;
    if version != b"HTTP/1.1" {
        return Err("version");
    }
    let mut headers = Vec::new();
    while let Some(line) = next_line() {
        headers.push(header(line).ok_or("header")?);
    }

    let count = |name: &str| headers.iter().filter(|(n, _)| n.eq_ignore_ascii_case(name)).count();
    let lengths = count("content-length");
    if lengths > 1 || (lengths == 1 && count("transfer-encoding") > 0) {
        return Err("ambiguous length");
    }
    Ok(Some(Head { method, target, headers, len: end + 4 }))
}
```

### Files
```python file=problem.py
import re

from gymkit.spec import Problem


def reference(text, pad):
    data = text.replace("{pad}", "x" * pad).encode()
    end = data[:8192].find(b"\r\n\r\n")
    if end < 0:
        return ["error too large"] if len(data) > 8192 else ["incomplete"]
    first, *lines = data[:end].split(b"\r\n")
    match = re.fullmatch(rb"([A-Z]+) (/[\x21-\x7e]*) (.*)", first, re.S)
    if not match:
        return ["error request line"]
    if match[3] != b"HTTP/1.1":
        return ["error version"]
    out, names = [f"{match[1].decode()} {match[2].decode()}"], []
    for line in lines:
        header = re.fullmatch(rb"([A-Za-z0-9_-]+):([^\r\n\0]*)", line)
        if not header:
            return ["error header"]
        names.append(header[1].decode().lower())
        value = header[2].strip(b" \t").decode()
        out.append(f"{header[1].decode()}={value}")
    if names.count("content-length") > 1 or {"content-length", "transfer-encoding"} <= set(names):
        return ["error ambiguous length"]
    return out + [f"length {end + 4}", "borrowed"]


def cases():
    get = "GET / HTTP/1.1\r\n"
    texts = [
        "GET /a?b=1 HTTP/1.1\r\nHost: example.org\r\nAccept: */*\r\n\r\n",
        get + "\r\n", get, "", "GET / HTTP/1.1\r\nHost: a\r\n\r",
        "POST /x HTTP/1.1\r\ncontent-length: 4\r\n\r\nbody\r\n\r\n",
        get + "A:\r\nB: \t \r\nC:\t x y \t\r\n\r\n", get + "Time: 10:30:00\r\nX_1: é\r\n\r\n",
        "get / HTTP/1.1\r\n\r\n", "GET  / HTTP/1.1\r\n\r\n", "GET x HTTP/1.1\r\n\r\n", "GET /é HTTP/1.1\r\n\r\n",
        "GET /\r\n\r\n", "GET /a b HTTP/1.1\r\n\r\n", "GET / HTTP/1.0\r\n\r\n", "GET / HTTP/1.1 \r\n\r\n", "GET / HTTP/1.1\nHost: a\r\n\r\n",
        " / HTTP/1.1\r\n\r\n", "\r\n\r\n", "GET /\t HTTP/1.1\r\n\r\n", "GET / HTTP/1.0\r\nbad\r\n\r\n",
        get + "Host : a\r\n\r\n", get + ": a\r\n\r\n", get + "Host\r\n\r\n", get + " folded: a\r\n\r\n",
        get + "A: b\nC: d\r\n\r\n", get + "A: b\rC\r\n\r\n", get + "A: \u0000\r\n\r\n", get + "Näme: a\r\n\r\n", get + "A: b\r\r\n\r\n",
        get + "Content-Length: 3\r\ncontent-LENGTH: 3\r\n\r\n", get + "Transfer-Encoding: chunked\r\nContent-Length: 3\r\n\r\n",
        get + "Transfer-Encoding: a\r\nTransfer-Encoding: b\r\n\r\n", get + "Content-Length: 1\r\nContent-Length: 1\r\nbad\r\n\r\n",
    ]
    room = 8192 - len(get + "A: \r\n\r\n")
    padded = [("A: {pad}\r\n\r\n", room), ("A: {pad}\r\n\r\n", room + 1), ("A: {pad}", 8000), ("A: {pad}", 9000), ("\r\n{pad}", 9000)]
    return ([{"text": t, "pad": 0} for t in texts]
            + [{"text": get + t, "pad": n, "_name": f"about {n} bytes of padding"} for t, n in padded])


def build():
    return Problem(slug="request_head", title="Parse an HTTP request head without copying", difficulty="hard",
                   summary="zero-copy, byte parsing, HTTP, lifetimes, input limits", params=['text', 'pad'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let text: String = gym_io::arg(args, 0);
        let pad: usize = gym_io::arg(args, 1);
        gym_io::timed(move || {
            let data = text.replace("{pad}", &"x".repeat(pad)).into_bytes();
            let head = match parse_head(&data) {
                Ok(Some(head)) => head,
                Ok(None) => return vec!["incomplete".to_string()],
                Err(e) => return vec![format!("error {e}")],
            };
            let mut out = vec![format!("{} {}", head.method, head.target)];
            let range = data.as_ptr_range();
            let inside = |s: &[u8]| s.is_empty() || (range.contains(&s.as_ptr()) && s.as_ptr_range().end <= range.end);
            let mut borrowed = inside(head.method.as_bytes()) && inside(head.target.as_bytes());
            for (name, value) in &head.headers {
                borrowed &= inside(name.as_bytes()) && inside(value);
                out.push(format!("{name}={}", String::from_utf8_lossy(value)));
            }
            out.push(format!("length {}", head.len));
            out.push(if borrowed { "borrowed" } else { "copied" }.into());
            out
        })
    }));
}
```

### Editorial
Finding the terminator first separates the question of whether the input is complete from the question of whether it is valid. After that the parser works on a fixed slice.

Each helper returns `Option`, and the caller attaches the message. This keeps the order of errors visible in one place. Slice patterns such as `[b' ' | b'\t', rest @ ..]` trim bytes without converting them to text.

`text` accepts only ASCII bytes, so its UTF-8 check cannot fail. The standard library offers `from_utf8_unchecked` for this situation. The check on a few bytes is cheap, and keeping it avoids an unsafe block.

Header values stay `&[u8]` because HTTP allows bytes that are not valid UTF-8. Rejecting a bare `\r` or `\n` matters for the same reason as rule 3: a proxy that treats it as a line break would see different headers.

```rust
#[derive(Debug)]
struct Head<'a> {
    method: &'a str,
    target: &'a str,
    headers: Vec<(&'a str, &'a [u8])>,
    len: usize,
}

const LIMIT: usize = 8192;

fn split_at_byte(s: &[u8], b: u8) -> Option<(&[u8], &[u8])> {
    let i = s.iter().position(|&x| x == b)?;
    Some((&s[..i], &s[i + 1..]))
}

fn text(s: &[u8], allowed: impl Fn(u8) -> bool) -> Option<&str> {
    if s.is_empty() || !s.iter().all(|&b| allowed(b)) {
        return None;
    }
    std::str::from_utf8(s).ok()
}

fn trim(mut s: &[u8]) -> &[u8] {
    while let [b' ' | b'\t', rest @ ..] = s { s = rest; }
    while let [rest @ .., b' ' | b'\t'] = s { s = rest; }
    s
}

fn request_line(line: &[u8]) -> Option<(&str, &str, &[u8])> {
    let (method, rest) = split_at_byte(line, b' ')?;
    let (target, version) = split_at_byte(rest, b' ')?;
    let method = text(method, |b| b.is_ascii_uppercase())?;
    let target = text(target, |b| b.is_ascii_graphic())?;
    target.starts_with('/').then(|| (method, target, version))
}

fn header(line: &[u8]) -> Option<(&str, &[u8])> {
    let (name, value) = split_at_byte(line, b':')?;
    let name = text(name, |b| b.is_ascii_alphanumeric() || b == b'-' || b == b'_')?;
    if value.iter().any(|b| matches!(b, b'\r' | b'\n' | 0)) {
        return None;
    }
    Some((name, trim(value)))
}

fn parse_head(buf: &[u8]) -> Result<Option<Head<'_>>, &'static str> {
    let window = &buf[..buf.len().min(LIMIT)];
    let end = match window.windows(4).position(|w| w == b"\r\n\r\n") {
        Some(end) => end,
        None if buf.len() > LIMIT => return Err("too large"),
        None => return Ok(None),
    };

    let mut rest = &buf[..end + 2];
    let mut next_line = || {
        let i = rest.windows(2).position(|w| w == b"\r\n")?;
        let line = &rest[..i];
        rest = &rest[i + 2..];
        Some(line)
    };
    let (method, target, version) = next_line().and_then(request_line).ok_or("request line")?;
    if version != b"HTTP/1.1" {
        return Err("version");
    }
    let mut headers = Vec::new();
    while let Some(line) = next_line() {
        headers.push(header(line).ok_or("header")?);
    }

    let count = |name: &str| headers.iter().filter(|(n, _)| n.eq_ignore_ascii_case(name)).count();
    let lengths = count("content-length");
    if lengths > 1 || (lengths == 1 && count("transfer-encoding") > 0) {
        return Err("ambiguous length");
    }
    Ok(Some(Head { method, target, headers, len: end + 4 }))
}
```

## Count the allocations in a loop
id: count_allocs
minutes: 11
summary: Install a counting allocator and compare two ways of updating a map with borrowed keys.
concepts: GlobalAlloc, allocation, HashMap, entry, performance

```rust
use std::alloc::{GlobalAlloc, Layout, System};
use std::collections::HashMap;
use std::sync::atomic::{AtomicUsize, Ordering};

struct Counting;
static COUNT: AtomicUsize = AtomicUsize::new(0);

// SAFETY: both methods pass their arguments unchanged to the system allocator.
unsafe impl GlobalAlloc for Counting {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        COUNT.fetch_add(1, Ordering::Relaxed);
        System.alloc(layout)
    }

    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        System.dealloc(ptr, layout)
    }
}

#[global_allocator]
static ALLOCATOR: Counting = Counting;

fn allocations(work: impl FnOnce()) -> usize {
    let before = COUNT.load(Ordering::Relaxed);
    work();
    COUNT.load(Ordering::Relaxed) - before
}

fn main() {
    let text = "tea milk tea ".repeat(1000);
    let words: Vec<&str> = text.split_whitespace().collect();

    let with_entry = allocations(|| {
        let mut counts: HashMap<String, u32> = HashMap::new();
        for w in &words { *counts.entry(w.to_string()).or_default() += 1; }
        assert_eq!(counts["tea"], 2000);
    });
    let with_lookup = allocations(|| {
        let mut counts: HashMap<String, u32> = HashMap::new();
        for &w in &words {
            match counts.get_mut(w) {
                Some(n) => *n += 1,
                None => { counts.insert(w.to_owned(), 1); }
            }
        }
        assert_eq!(counts["tea"], 2000);
    });
    assert!(with_entry >= 3000);
    assert!(with_lookup < 10);
}
```

`entry` takes ownership of its key, so the first version builds a `String` for each of the 3,000 words and throws most of them away. The second version looks up a borrowed `&str` and allocates only when a word is new. Rust allows this because `String` implements `Borrow<str>`.

If the input outlives the map, `HashMap<&str, u32>` avoids string allocations entirely. Then `entry(w)` is fine, since copying a `&str` is cheap.

Counting allocations gives the same answer on every run, unlike a timing. It suits a regression test. Confirm that a change matters with a benchmark in release mode, because the optimizer changes the relative cost of everything else.

`#[global_allocator]` applies to the whole program, including the standard library. A program can have only one. Keep it out of a library and put it in a test or a binary.

## Summarize a measurement file with few allocations
id: station_stats
summary: Aggregate millions of text rows with fixed-point parsing and no allocation per row.
difficulty: hard
minutes: 40
concepts: byte parsing, HashMap, fixed-point, allocation, performance

A weather archive has one reading per line, such as `Oslo;-3.5`. Implement `summarize`, which returns one `Stats` per station sorted by name in byte order. Temperatures are stored as whole tenths of a degree, so `-3.5` becomes `-35`.

Every line ends with `\n`. A valid line has a nonempty UTF-8 name without `;`, one `;`, an optional `-`, one to four digits, a `.` and exactly one digit. For the first invalid line, return `Err` with its line number, starting at 1. A last line without `\n` is invalid. An empty input gives an empty list.

The grader counts allocations. For 200,000 rows from 400 stations it allows 3,000, so you cannot create a `String` per row.

### Hints
- Key the map with &[u8] or &str slices of the input and convert them to String at the end.
- "-0.5" has the integer part 0. Apply the sign after combining all the digits.
- slice::split on b'\n' yields one extra empty piece after the final newline. split_inclusive keeps the terminator, which lets you detect a truncated last line.

### Starter
```rust
#[derive(Debug, PartialEq)]
struct Stats { name: String, min: i32, max: i32, sum: i64, count: u64 }

fn summarize(data: &[u8]) -> Result<Vec<Stats>, usize> {
    Ok(Vec::new())
}
```

### Solution
```rust
use std::collections::HashMap;

#[derive(Debug, PartialEq)]
struct Stats { name: String, min: i32, max: i32, sum: i64, count: u64 }

fn tenths(text: &[u8]) -> Option<i32> {
    let (negative, digits) = match text {
        [b'-', rest @ ..] => (true, rest),
        _ => (false, text),
    };
    let (whole, last) = match digits {
        [whole @ .., b'.', last] => (whole, last),
        _ => return None,
    };
    if whole.is_empty() || whole.len() > 4 {
        return None;
    }
    let mut n = 0;
    for b in whole.iter().chain([last]) {
        if !b.is_ascii_digit() {
            return None;
        }
        n = n * 10 + i32::from(b - b'0');
    }
    Some(if negative { -n } else { n })
}

fn row(line: &[u8]) -> Option<(&[u8], i32)> {
    let line = line.strip_suffix(b"\n")?;
    let split = line.iter().position(|&b| b == b';')?;
    if split == 0 {
        return None;
    }
    Some((&line[..split], tenths(&line[split + 1..])?))
}

fn summarize(data: &[u8]) -> Result<Vec<Stats>, usize> {
    let mut stations: HashMap<&[u8], Stats> = HashMap::new();
    for (i, line) in data.split_inclusive(|&b| b == b'\n').enumerate() {
        let (name, t) = row(line).ok_or(i + 1)?;
        if let Some(s) = stations.get_mut(name) {
            s.min = s.min.min(t);
            s.max = s.max.max(t);
            s.sum += i64::from(t);
            s.count += 1;
        } else {
            let text = std::str::from_utf8(name).map_err(|_| i + 1)?;
            let first = Stats { name: text.to_owned(), min: t, max: t, sum: i64::from(t), count: 1 };
            stations.insert(name, first);
        }
    }
    let mut out: Vec<Stats> = stations.into_values().collect();
    out.sort_unstable_by(|a, b| a.name.cmp(&b.name));
    Ok(out)
}
```

### Files
```python file=problem.py
import re

from gymkit.spec import Problem

ROW = re.compile(rb"([^;\n]+);(-?)([0-9]{1,4})\.([0-9])\n")


def generated(rows):
    return b"".join(b"station-%d;%s%d.%d\n" % (i * 7919 % 400, b"-" if i % 3 == 0 else b"", i * 31 % 1000, i % 10)
                    for i in range(rows))


def reference(data, rows):
    raw = generated(rows) if rows else data.replace("\\xff", "\udcff").encode("utf-8", "surrogateescape")
    stats = {}
    for i, line in enumerate(re.findall(rb"[^\n]*\n|[^\n]+", raw), 1):
        match = ROW.fullmatch(line)
        try:
            name = match[1].decode()
        except (TypeError, UnicodeDecodeError):
            return [f"error line {i}"]
        t = int(match[3] + match[4]) * (-1 if match[2] else 1)
        lo, hi, total, n = stats.get(name, (t, t, 0, 0))
        stats[name] = min(lo, t), max(hi, t), total + t, n + 1
    out = [f"{name} {' '.join(map(str, stats[name]))}" for name in sorted(stats, key=str.encode)]
    return out + ["few allocations"]


def cases():
    texts = [
        "", "Oslo;-3.5\n", "Oslo;-3.5\nRome;21.0\nOslo;4.5\n", "a;-0.5\na;0.0\na;0.5\n", "a;-0.0\n",
        "b;9999.9\nb;-9999.9\n", "b;1.0\nB;1.0\nà;1.0\na b;1.0\na;1.0\n", "São Paulo;007.5\n",
        "a;1.0", "a;1.0\nb;2", "\n", "a;1.0\n\n", ";1.0\n", "a;1\n", "a;1.\n", "a;.5\n", "a;1.25\n", "a;12345.0\n",
        "a;--1.0\n", "a;+1.0\n", "a;-\n", "a;-.5\n", "a;1.0\r\n", "a;b;1.0\n", "a 1.0\n", "a;1.x\n", "a;x.1\n", "a; 1.0\n",
        "a;1.0\nb;2.0\nc;?\nd;?\n", "a;1.0\n\\xff;1.0\n", "a;1.0\n\\xff;x\n",
    ]
    return ([{"data": t, "rows": 0} for t in texts]
            + [{"data": "", "rows": 200_000, "_name": "200,000 rows from 400 stations"}])


def build():
    return Problem(slug="station_stats", title="Summarize a measurement file with few allocations", difficulty="hard",
                   summary="byte parsing, HashMap, fixed-point, allocation, performance", params=['data', 'rows'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

mod counting {
    use std::alloc::{GlobalAlloc, Layout, System};
    use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};
    pub static COUNT: AtomicUsize = AtomicUsize::new(0);
    pub struct Counting;
    unsafe impl GlobalAlloc for Counting {
        unsafe fn alloc(&self, layout: Layout) -> *mut u8 { COUNT.fetch_add(1, Relaxed); System.alloc(layout) }
        unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) { System.dealloc(ptr, layout) }
        unsafe fn realloc(&self, ptr: *mut u8, layout: Layout, size: usize) -> *mut u8 { COUNT.fetch_add(1, Relaxed); System.realloc(ptr, layout, size) }
    }
    #[global_allocator]
    static ALLOCATOR: Counting = Counting;
}

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let text: String = gym_io::arg(args, 0);
        let rows: usize = gym_io::arg(args, 1);
        let mut data = Vec::new();
        for (i, part) in text.split("\\xff").enumerate() {
            if i > 0 { data.push(255); }
            data.extend_from_slice(part.as_bytes());
        }
        for i in 0..rows {
            let sign = if i % 3 == 0 { "-" } else { "" };
            data.extend_from_slice(format!("station-{};{sign}{}.{}\n", i * 7919 % 400, i * 31 % 1000, i % 10).as_bytes());
        }
        gym_io::timed(move || {
            let count = || counting::COUNT.load(std::sync::atomic::Ordering::Relaxed);
            let before = count();
            let result = summarize(&data);
            let used = count() - before;
            match result {
                Err(line) => vec![format!("error line {line}")],
                Ok(stats) => {
                    let mut out: Vec<String> = stats.iter()
                        .map(|s| format!("{} {} {} {} {}", s.name, s.min, s.max, s.sum, s.count)).collect();
                    out.push(if used <= 3000 { "few allocations".into() } else { format!("{used} allocations, limit 3000") });
                    out
                }
            }
        })
    }));
}
```

### Editorial
The keys borrow from `data`, so a row for a known station costs one hash lookup and four integer updates. Each new station allocates one string, and the map grows a few times.

UTF-8 is checked once per station instead of once per row. Every later row with the same bytes has a valid name as well. If a line has a bad name and a bad number, both checks report the same line number, so their order does not matter.

Fixed-point integers make the sum exact and independent of the order of rows. Adding `f64` tenths would accumulate rounding errors and parse more slowly.

For very large files the hash function dominates. The next steps are a faster hash for short keys and splitting the file at newlines between threads, then merging the maps. Both leave `row` unchanged.

```rust
use std::collections::HashMap;

#[derive(Debug, PartialEq)]
struct Stats { name: String, min: i32, max: i32, sum: i64, count: u64 }

fn tenths(text: &[u8]) -> Option<i32> {
    let (negative, digits) = match text {
        [b'-', rest @ ..] => (true, rest),
        _ => (false, text),
    };
    let (whole, last) = match digits {
        [whole @ .., b'.', last] => (whole, last),
        _ => return None,
    };
    if whole.is_empty() || whole.len() > 4 {
        return None;
    }
    let mut n = 0;
    for b in whole.iter().chain([last]) {
        if !b.is_ascii_digit() {
            return None;
        }
        n = n * 10 + i32::from(b - b'0');
    }
    Some(if negative { -n } else { n })
}

fn row(line: &[u8]) -> Option<(&[u8], i32)> {
    let line = line.strip_suffix(b"\n")?;
    let split = line.iter().position(|&b| b == b';')?;
    if split == 0 {
        return None;
    }
    Some((&line[..split], tenths(&line[split + 1..])?))
}

fn summarize(data: &[u8]) -> Result<Vec<Stats>, usize> {
    let mut stations: HashMap<&[u8], Stats> = HashMap::new();
    for (i, line) in data.split_inclusive(|&b| b == b'\n').enumerate() {
        let (name, t) = row(line).ok_or(i + 1)?;
        if let Some(s) = stations.get_mut(name) {
            s.min = s.min.min(t);
            s.max = s.max.max(t);
            s.sum += i64::from(t);
            s.count += 1;
        } else {
            let text = std::str::from_utf8(name).map_err(|_| i + 1)?;
            let first = Stats { name: text.to_owned(), min: t, max: t, sum: i64::from(t), count: 1 };
            stations.insert(name, first);
        }
    }
    let mut out: Vec<Stats> = stations.into_values().collect();
    out.sort_unstable_by(|a, b| a.name.cmp(&b.name));
    Ok(out)
}
```

# 28 · Project · A key-value store that survives a crash
Append checksummed records to a log, recover after an interrupted write and merge old segments.

## Detect a half-written record
id: log_records
minutes: 13
summary: Frame each record with lengths and a CRC-32 so a reader can tell where valid data ends.
concepts: append-only log, CRC-32, durability, framing

Overwriting a file in place is risky. If power fails halfway through, the old value is gone and the new one is incomplete. A log only appends. An interrupted write can damage the last record, and everything before it stays intact.

```rust
fn crc32(bytes: &[u8]) -> u32 {
    let mut crc = !0u32;
    for &b in bytes {
        crc ^= u32::from(b);
        for _ in 0..8 {
            crc = (crc >> 1) ^ (0xEDB8_8320 & (crc & 1).wrapping_neg());
        }
    }
    !crc
}

const TOMBSTONE: u32 = u32::MAX;

fn encode(key: &str, value: Option<&[u8]>) -> Vec<u8> {
    let key_len = u16::try_from(key.len()).expect("key is too long");
    let value_len = value.map_or(TOMBSTONE, |v| v.len() as u32);
    let mut out = vec![0; 4];
    out.extend_from_slice(&key_len.to_le_bytes());
    out.extend_from_slice(&value_len.to_le_bytes());
    out.extend_from_slice(key.as_bytes());
    out.extend_from_slice(value.unwrap_or_default());
    let crc = crc32(&out[4..]);
    out[..4].copy_from_slice(&crc.to_le_bytes());
    out
}

fn intact(record: &[u8]) -> bool {
    record.len() >= 10 && record[..4] == crc32(&record[4..]).to_le_bytes()
}

fn main() {
    assert_eq!(crc32(b"123456789"), 0xCBF4_3926);
    let mut record = encode("tea", Some(b"green"));
    assert_eq!(record.len(), 10 + 3 + 5);
    assert_eq!(record[4..10], [3, 0, 5, 0, 0, 0]);
    assert!(intact(&record));

    record[15] ^= 1;
    assert!(!intact(&record));
    assert!(!intact(&encode("tea", None)[..12]));
}
```

| Offset | Size | Field |
|---|---|---|
| 0 | 4 | CRC-32 of everything after this field, little-endian |
| 4 | 2 | Key length |
| 6 | 4 | Value length, or `0xFFFFFFFF` for a deletion |
| 10 | key length | Key, UTF-8 |
| then | value length | Value bytes. A deletion has none. |

A log cannot remove an earlier record, so deleting a key appends a marker called a tombstone. The special length keeps a deletion distinct from an empty value.

The checksum catches a flipped bit and also the case where a file system extended the file but never wrote the data. It covers the lengths, because a damaged length would send the reader to the wrong place.

A CRC detects accidents. Anyone who edits the file on purpose can recompute it.

## Recover the valid part of a log
id: replay_log
summary: Replay a log into a map and find the offset where its last intact record ends.
difficulty: hard
minutes: 35
concepts: recovery, CRC-32, byte parsing, BTreeMap

Implement `replay` for the record format in the preceding lesson. Apply the records in order. A value replaces the older one for its key, and a tombstone removes the key.

Stop at the first record that is incomplete or has a wrong checksum. Return the map and the number of bytes before that record. The store will continue writing from there. An empty log gives an empty map and 0.

After a crash the bytes can contain anything. A damaged length may claim 4 GB, so check it against the remaining input before you slice or allocate. A record with a correct checksum has a valid UTF-8 key.

### Hints
- Write a function that takes the remaining bytes and returns Option<(record, size)>. None means stop.
- slice::get with a range returns None when the record extends past the end.
- Compute the total size in usize before slicing. A tombstone has a value length of zero for this purpose.

### Starter
```rust
use std::collections::BTreeMap;

const TOMBSTONE: u32 = u32::MAX;

fn crc32(bytes: &[u8]) -> u32 {
    let mut crc = !0u32;
    for &b in bytes {
        crc ^= u32::from(b);
        for _ in 0..8 {
            crc = (crc >> 1) ^ (0xEDB8_8320 & (crc & 1).wrapping_neg());
        }
    }
    !crc
}

fn replay(log: &[u8]) -> (BTreeMap<String, Vec<u8>>, usize) {
    todo!()
}
```

### Solution
```rust
use std::collections::BTreeMap;

const TOMBSTONE: u32 = u32::MAX;

fn crc32(bytes: &[u8]) -> u32 {
    let mut crc = !0u32;
    for &b in bytes {
        crc ^= u32::from(b);
        for _ in 0..8 {
            crc = (crc >> 1) ^ (0xEDB8_8320 & (crc & 1).wrapping_neg());
        }
    }
    !crc
}

struct Record<'a> { key: &'a str, value: Option<&'a [u8]>, size: usize }

fn decode(log: &[u8]) -> Option<Record<'_>> {
    let crc = u32::from_le_bytes(log.get(..4)?.try_into().ok()?);
    let key_len = u16::from_le_bytes(log.get(4..6)?.try_into().ok()?) as usize;
    let value_len = u32::from_le_bytes(log.get(6..10)?.try_into().ok()?);
    let stored = if value_len == TOMBSTONE { 0 } else { value_len as usize };
    let size = 10 + key_len + stored;
    let body = log.get(4..size)?;
    if crc32(body) != crc {
        return None;
    }
    let (key, value) = log[10..size].split_at(key_len);
    Some(Record {
        key: std::str::from_utf8(key).ok()?,
        value: (value_len != TOMBSTONE).then(|| value),
        size,
    })
}

fn replay(log: &[u8]) -> (BTreeMap<String, Vec<u8>>, usize) {
    let mut map = BTreeMap::new();
    let mut at = 0;
    while let Some(record) = decode(&log[at..]) {
        match record.value {
            Some(value) => { map.insert(record.key.to_owned(), value.to_vec()); }
            None => { map.remove(record.key); }
        }
        at += record.size;
    }
    (map, at)
}
```

### Files
```python file=problem.py
import zlib

from gymkit.spec import Problem


def encode(key, value):
    key, data = key.encode(), b"" if value is None else value.encode()
    size = 0xFFFFFFFF if value is None else len(data)
    body = len(key).to_bytes(2, "little") + size.to_bytes(4, "little") + key + data
    return zlib.crc32(body).to_bytes(4, "little") + body


def reference(log):
    raw, at, live = bytes(log), 0, {}
    while len(raw) - at >= 10:
        key_len = int.from_bytes(raw[at + 4:at + 6], "little")
        size = int.from_bytes(raw[at + 6:at + 10], "little")
        end = at + 10 + key_len + (0 if size == 0xFFFFFFFF else size)
        if end > len(raw) or zlib.crc32(raw[at + 4:end]) != int.from_bytes(raw[at:at + 4], "little"):
            break
        key = raw[at + 10:at + 10 + key_len].decode()
        if size == 0xFFFFFFFF:
            live.pop(key, None)
        else:
            live[key] = raw[at + 10 + key_len:end].decode()
        at = end
    return [f"{k}={live[k]}" for k in sorted(live, key=str.encode)] + [f"valid {at}"]


def cases():
    a, b, gone = encode("tea", "green"), encode("café", "東京"), encode("tea", None)
    def flip(raw, i): return raw[:i] + bytes([raw[i] ^ 1]) + raw[i + 1:]
    logs = {
        "empty": b"", "two records": a + b, "replace": a + encode("tea", "black"), "delete": a + b + gone,
        "delete a missing key": gone + b, "delete and add": a + gone + encode("tea", ""),
        "empty key and value": encode("", "") + encode("k", ""),
        "header cut short": a + b[:7], "value cut short": a + b[:-1], "only a checksum": a[:4],
        "damaged value": a + flip(b, len(b) - 1) + encode("x", "1"), "damaged key length": a + flip(b, 5) + b,
        "damaged checksum": flip(a, 0) + b, "huge value length": a + bytes(4) + b"\x01\x00\xfe\xff\xff\xff" + b"k" * 30,
        "tombstone turned into a value": a + flip(gone, 6) + b, "zeros at the end": a + bytes(64),
        "every prefix matters": (a + b + gone)[:len(a) + 9], "long value": encode("k", "v" * 70_000) + a,
    }
    return [{"log": list(raw), "_name": name} for name, raw in logs.items()]


def build():
    return Problem(slug="replay_log", title="Recover the valid part of a log", difficulty="hard",
                   summary="recovery, CRC-32, byte parsing, BTreeMap", params=['log'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let log: Vec<u8> = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let (map, valid) = replay(&log);
            let mut out: Vec<String> = map.iter()
                .map(|(k, v)| format!("{k}={}", String::from_utf8_lossy(v))).collect();
            out.push(format!("valid {valid}"));
            out
        })
    }));
}
```

### Editorial
`decode` checks each length before using it. `log.get(4..size)?` returns `None` for a record that extends past the end, and no memory is allocated until the checksum matches.

Zeros at the end of a file are common after a crash. Ten zero bytes describe a record with an empty key and an empty value, and its checksum field is 0. The CRC-32 of six zero bytes is not 0, so the record is rejected. A plain sum of bytes would accept it.

Stopping at the first bad record is right for a torn write at the end. If intact records follow the damage, the disk itself lost data. Production databases tell these cases apart and refuse to start on the second one instead of silently dropping the later records.

```rust
use std::collections::BTreeMap;

const TOMBSTONE: u32 = u32::MAX;

fn crc32(bytes: &[u8]) -> u32 {
    let mut crc = !0u32;
    for &b in bytes {
        crc ^= u32::from(b);
        for _ in 0..8 {
            crc = (crc >> 1) ^ (0xEDB8_8320 & (crc & 1).wrapping_neg());
        }
    }
    !crc
}

struct Record<'a> { key: &'a str, value: Option<&'a [u8]>, size: usize }

fn decode(log: &[u8]) -> Option<Record<'_>> {
    let crc = u32::from_le_bytes(log.get(..4)?.try_into().ok()?);
    let key_len = u16::from_le_bytes(log.get(4..6)?.try_into().ok()?) as usize;
    let value_len = u32::from_le_bytes(log.get(6..10)?.try_into().ok()?);
    let stored = if value_len == TOMBSTONE { 0 } else { value_len as usize };
    let size = 10 + key_len + stored;
    let body = log.get(4..size)?;
    if crc32(body) != crc {
        return None;
    }
    let (key, value) = log[10..size].split_at(key_len);
    Some(Record {
        key: std::str::from_utf8(key).ok()?,
        value: (value_len != TOMBSTONE).then(|| value),
        size,
    })
}

fn replay(log: &[u8]) -> (BTreeMap<String, Vec<u8>>, usize) {
    let mut map = BTreeMap::new();
    let mut at = 0;
    while let Some(record) = decode(&log[at..]) {
        match record.value {
            Some(value) => { map.insert(record.key.to_owned(), value.to_vec()); }
            None => { map.remove(record.key); }
        }
        at += record.size;
    }
    (map, at)
}
```

## Keep offsets in memory and values on disk
id: log_index
minutes: 11
summary: Index the position of each value in a stream and read it back with seek and read_exact.
concepts: Seek, Read, HashMap, index, traits

A map from keys to values needs memory for all the data. A map from keys to positions needs memory for the keys only.

```rust
use std::collections::HashMap;
use std::io::{self, Cursor, Read, Seek, SeekFrom, Write};

struct Notes<F> { file: F, end: u64, index: HashMap<String, (u64, usize)> }

impl<F: Read + Write + Seek> Notes<F> {
    fn put(&mut self, key: &str, text: &[u8]) -> io::Result<()> {
        self.file.seek(SeekFrom::Start(self.end))?;
        self.file.write_all(text)?;
        self.index.insert(key.to_owned(), (self.end, text.len()));
        self.end += text.len() as u64;
        Ok(())
    }

    fn get(&mut self, key: &str) -> io::Result<Option<Vec<u8>>> {
        let (at, len) = match self.index.get(key) {
            Some(&found) => found,
            None => return Ok(None),
        };
        let mut text = vec![0; len];
        self.file.seek(SeekFrom::Start(at))?;
        self.file.read_exact(&mut text)?;
        Ok(Some(text))
    }
}

fn main() -> io::Result<()> {
    let mut notes = Notes { file: Cursor::new(Vec::new()), end: 0, index: HashMap::new() };
    notes.put("a", b"first")?;
    notes.put("b", b"second")?;
    notes.put("a", b"third")?;
    assert_eq!(notes.get("a")?.unwrap(), b"third");
    assert_eq!(notes.get("b")?.unwrap(), b"second");
    assert_eq!(notes.get("c")?, None);
    assert_eq!(notes.file.get_ref(), b"firstsecondthird");
    Ok(())
}
```

`F` can be a `File` or a `Cursor<Vec<u8>>`. Tests use the cursor and run without touching the disk. Because `get` moves the file position, it needs `&mut self`.

The order of the lines in `put` matters. `write_all` can fail after writing part of the text. The `?` then leaves before `index` and `end` change, so the old value stays readable, and the next `put` starts at the same `end` and overwrites the partial bytes.

That leaves one problem. If the next write is shorter than the failed one, some of the partial bytes remain after it. A reader that replays the file later would find them. A real log cuts the file back to `end` with `File::set_len` before it continues.

The bytes of `first` stay in the file with nothing pointing at them. Reclaiming that space is the job of compaction, later in this chapter.

## Build a store that recovers from failed writes
id: kv_store
summary: Combine the log and the index into a store that stays correct after failed writes and torn records.
difficulty: hard
minutes: 60
concepts: durability, Seek, Read, Write, error handling, recovery

Implement `Store<D>` on any `Disk`, a trait that adds `set_len` to `Read + Write + Seek`. Use the record format from this chapter. The starter contains `encode` and `decode`.

- `open` replays the disk from the start, cuts off everything after the last intact record and builds the index.
- `put` appends a record.
- `get` reads the value from the disk. Keep only keys and positions in memory.
- `delete` appends a tombstone and returns `true` if the key exists. Otherwise it returns `false` and writes nothing.

If a write fails, return the error. The store must keep working as if the call had never happened: `get` still returns the old value, and later records remain readable after the disk is opened again. The grader makes writes fail after a given number of bytes and truncates the disk between two openings.

A read during `get` should touch only the requested record. You may read the whole disk into memory during `open`.

### Hints
- Track the end of the last good record yourself. Seek to it before each write, because get moves the position.
- When a write fails, call set_len to remove the partial record, then return the original error. Change the index only after success.
- The value starts 10 + key.len() bytes after the start of its record.

### Starter
```rust
use std::collections::HashMap;
use std::io::{self, Read, Seek, SeekFrom, Write};

trait Disk: Read + Write + Seek {
    fn set_len(&mut self, len: u64) -> io::Result<()>;
}

const TOMBSTONE: u32 = u32::MAX;

fn crc32(bytes: &[u8]) -> u32 {
    let mut crc = !0u32;
    for &b in bytes {
        crc ^= u32::from(b);
        for _ in 0..8 {
            crc = (crc >> 1) ^ (0xEDB8_8320 & (crc & 1).wrapping_neg());
        }
    }
    !crc
}

fn encode(key: &str, value: Option<&[u8]>) -> io::Result<Vec<u8>> {
    let too_long = |_| io::Error::new(io::ErrorKind::InvalidInput, "record is too long");
    let key_len = u16::try_from(key.len()).map_err(too_long)?;
    let value_len = value.map_or(Ok(TOMBSTONE), |v| u32::try_from(v.len())).map_err(too_long)?;
    let mut out = vec![0; 4];
    out.extend_from_slice(&key_len.to_le_bytes());
    out.extend_from_slice(&value_len.to_le_bytes());
    out.extend_from_slice(key.as_bytes());
    out.extend_from_slice(value.unwrap_or_default());
    let crc = crc32(&out[4..]);
    out[..4].copy_from_slice(&crc.to_le_bytes());
    Ok(out)
}

/// The key, the value length (None for a tombstone) and the record size.
fn decode(log: &[u8]) -> Option<(&str, Option<usize>, usize)> {
    let crc = u32::from_le_bytes(log.get(..4)?.try_into().ok()?);
    let key_len = u16::from_le_bytes(log.get(4..6)?.try_into().ok()?) as usize;
    let value_len = u32::from_le_bytes(log.get(6..10)?.try_into().ok()?);
    let value_len = (value_len != TOMBSTONE).then(|| value_len as usize);
    let size = 10 + key_len + value_len.unwrap_or(0);
    if crc32(log.get(4..size)?) != crc {
        return None;
    }
    Some((std::str::from_utf8(&log[10..10 + key_len]).ok()?, value_len, size))
}

struct Store<D> {
    disk: D,
}

impl<D: Disk> Store<D> {
    fn open(disk: D) -> io::Result<Self> {
        Ok(Self { disk })
    }

    fn put(&mut self, key: &str, value: &[u8]) -> io::Result<()> {
        todo!()
    }

    fn get(&mut self, key: &str) -> io::Result<Option<Vec<u8>>> {
        todo!()
    }

    fn delete(&mut self, key: &str) -> io::Result<bool> {
        todo!()
    }
}
```

### Solution
```rust
use std::collections::HashMap;
use std::io::{self, Read, Seek, SeekFrom, Write};

trait Disk: Read + Write + Seek {
    fn set_len(&mut self, len: u64) -> io::Result<()>;
}

const TOMBSTONE: u32 = u32::MAX;

fn crc32(bytes: &[u8]) -> u32 {
    let mut crc = !0u32;
    for &b in bytes {
        crc ^= u32::from(b);
        for _ in 0..8 {
            crc = (crc >> 1) ^ (0xEDB8_8320 & (crc & 1).wrapping_neg());
        }
    }
    !crc
}

fn encode(key: &str, value: Option<&[u8]>) -> io::Result<Vec<u8>> {
    let too_long = |_| io::Error::new(io::ErrorKind::InvalidInput, "record is too long");
    let key_len = u16::try_from(key.len()).map_err(too_long)?;
    let value_len = value.map_or(Ok(TOMBSTONE), |v| u32::try_from(v.len())).map_err(too_long)?;
    let mut out = vec![0; 4];
    out.extend_from_slice(&key_len.to_le_bytes());
    out.extend_from_slice(&value_len.to_le_bytes());
    out.extend_from_slice(key.as_bytes());
    out.extend_from_slice(value.unwrap_or_default());
    let crc = crc32(&out[4..]);
    out[..4].copy_from_slice(&crc.to_le_bytes());
    Ok(out)
}

/// The key, the value length (None for a tombstone) and the record size.
fn decode(log: &[u8]) -> Option<(&str, Option<usize>, usize)> {
    let crc = u32::from_le_bytes(log.get(..4)?.try_into().ok()?);
    let key_len = u16::from_le_bytes(log.get(4..6)?.try_into().ok()?) as usize;
    let value_len = u32::from_le_bytes(log.get(6..10)?.try_into().ok()?);
    let value_len = (value_len != TOMBSTONE).then(|| value_len as usize);
    let size = 10 + key_len + value_len.unwrap_or(0);
    if crc32(log.get(4..size)?) != crc {
        return None;
    }
    Some((std::str::from_utf8(&log[10..10 + key_len]).ok()?, value_len, size))
}

struct Store<D> {
    disk: D,
    end: u64,
    index: HashMap<String, (u64, usize)>,
}

impl<D: Disk> Store<D> {
    fn open(mut disk: D) -> io::Result<Self> {
        let mut log = Vec::new();
        disk.seek(SeekFrom::Start(0))?;
        disk.read_to_end(&mut log)?;
        let mut index = HashMap::new();
        let mut at = 0;
        while let Some((key, value_len, size)) = decode(&log[at..]) {
            match value_len {
                Some(len) => { index.insert(key.to_owned(), ((at + 10 + key.len()) as u64, len)); }
                None => { index.remove(key); }
            }
            at += size;
        }
        if at < log.len() {
            disk.set_len(at as u64)?;
        }
        Ok(Self { disk, end: at as u64, index })
    }

    fn append(&mut self, record: &[u8]) -> io::Result<()> {
        self.disk.seek(SeekFrom::Start(self.end))?;
        if let Err(e) = self.disk.write_all(record).and_then(|_| self.disk.flush()) {
            self.disk.set_len(self.end)?;
            return Err(e);
        }
        self.end += record.len() as u64;
        Ok(())
    }

    fn put(&mut self, key: &str, value: &[u8]) -> io::Result<()> {
        let at = self.end + 10 + key.len() as u64;
        self.append(&encode(key, Some(value))?)?;
        self.index.insert(key.to_owned(), (at, value.len()));
        Ok(())
    }

    fn get(&mut self, key: &str) -> io::Result<Option<Vec<u8>>> {
        let (at, len) = match self.index.get(key) {
            Some(&found) => found,
            None => return Ok(None),
        };
        let mut value = vec![0; len];
        self.disk.seek(SeekFrom::Start(at))?;
        self.disk.read_exact(&mut value)?;
        Ok(Some(value))
    }

    fn delete(&mut self, key: &str) -> io::Result<bool> {
        if !self.index.contains_key(key) {
            return Ok(false);
        }
        self.append(&encode(key, None)?)?;
        self.index.remove(key);
        Ok(true)
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def size(key, value):
    return 10 + len(key.encode()) + len((value or "").encode())


def reference(ops):
    log, budget, out = [], None, []

    def live():
        state = {}
        for key, value in log:
            state[key] = value
        return {k: v for k, v in state.items() if v is not None}

    def append(key, value):
        nonlocal budget
        if budget is not None and budget < size(key, value):
            budget = None
            return False
        if budget is not None:
            budget -= size(key, value)
        log.append((key, value))
        return True

    for op, key, value in ops:
        if op == "put":
            answer = "ok" if append(key, value * 1) else "error"
        elif op == "get":
            answer = live().get(key)
            answer = "none" if answer is None else f"value {answer}"
        elif op == "delete":
            answer = "false" if key not in live() else "true" if append(key, None) else "error"
        elif op == "fail":
            budget, answer = int(key), "ok"
        else:
            if op == "crash":
                keep, at = sum(size(*r) for r in log) - int(key), 0
                for i, record in enumerate(log):
                    at += size(*record)
                    if at > keep:
                        del log[i:]
                        break
            answer = "opened"
        out.append(f"{answer} {sum(size(*r) for r in log)}")
    return out


def cases():
    def put(k, v): return ["put", k, v]
    def get(k): return ["get", k, ""]
    def delete(k): return ["delete", k, ""]
    def fail(n): return ["fail", str(n), ""]
    def crash(n): return ["crash", str(n), ""]
    again = ["reopen", "", ""]
    long, mixed, state = "x" * 9000, [], 5
    for i in range(250):
        state = state * 48271 % 2147483647
        key = "abcdef"[state // 11 % 6]
        mixed.append([put(key, str(i) * (state // 101 % 5)), put(key, f"v{i}"), get(key), delete(key), get(key), again,
                      fail(state // 13 % 40), crash(state // 17 % 30)][state % 8])
    rows = [
        [get("a"), delete("a"), again, get("a")],
        [put("a", "1"), put("b", "22"), get("a"), put("a", "333"), get("a"), get("b"), again, get("a"), get("b")],
        [put("a", "1"), delete("a"), get("a"), delete("a"), again, get("a"), put("a", ""), again, get("a")],
        [put("k", "old"), fail(5), put("k", "new"), get("k"), again, get("k"), put("k", "next"), get("k")],
        [put("k", "old"), fail(28), put("k", "a much longer value that fails"), put("z", ""), again, get("k"), get("z"), put("y", "1"), again, get("y")],
        [put("k", "old"), fail(3), delete("k"), get("k"), delete("k"), get("k"), again, get("k")],
        [put("a", "1"), put("b", "2"), crash(1), get("a"), get("b"), put("c", "3"), again, get("a"), get("c")],
        [put("a", "1"), put("b", "2222222222222222"), crash(1), put("c", ""), again, put("d", "4"), again, get("c"), get("d")],
        [put("a", "1"), delete("a"), crash(2), get("a")],
        [put("東京", "塔"), put("", "empty key"), get("東京"), get(""), again, get("東京"), get("")],
        [put("a", "1"), put("big", long), put("c", "2"), get("a"), get("big"), get("c"), get("a"), put("a", "3"), get("a")],
        mixed,
    ]
    return [{"ops": ops} for ops in rows]


def build():
    return Problem(slug="kv_store", title="Build a store that recovers from failed writes", difficulty="hard",
                   summary="durability, Seek, Read, Write, error handling, recovery", params=['ops'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

#[derive(Default)]
struct Shared { data: Vec<u8>, read: usize, budget: Option<usize> }

#[derive(Clone, Default)]
struct Memory { shared: std::rc::Rc<std::cell::RefCell<Shared>>, pos: usize }

impl std::io::Read for Memory {
    fn read(&mut self, buf: &mut [u8]) -> std::io::Result<usize> {
        let mut s = self.shared.borrow_mut();
        let from = self.pos.min(s.data.len());
        let n = buf.len().min(s.data.len() - from).min(4096);
        buf[..n].copy_from_slice(&s.data[from..from + n]);
        self.pos = from + n;
        s.read += n;
        Ok(n)
    }
}

impl std::io::Write for Memory {
    fn write(&mut self, buf: &[u8]) -> std::io::Result<usize> {
        let mut s = self.shared.borrow_mut();
        let mut n = buf.len();
        if let Some(left) = s.budget {
            if left == 0 && n > 0 {
                s.budget = None;
                return Err(std::io::Error::new(std::io::ErrorKind::Other, "disk is full"));
            }
            n = n.min(left);
            s.budget = Some(left - n);
        }
        let end = self.pos + n;
        if s.data.len() < end { s.data.resize(end, 0); }
        s.data[self.pos..end].copy_from_slice(&buf[..n]);
        self.pos = end;
        Ok(n)
    }
    fn flush(&mut self) -> std::io::Result<()> { Ok(()) }
}

impl std::io::Seek for Memory {
    fn seek(&mut self, to: std::io::SeekFrom) -> std::io::Result<u64> {
        let len = self.shared.borrow().data.len() as i64;
        let at = match to {
            std::io::SeekFrom::Start(n) => n as i64,
            std::io::SeekFrom::End(n) => len + n,
            std::io::SeekFrom::Current(n) => self.pos as i64 + n,
        };
        self.pos = usize::try_from(at).map_err(|_| std::io::Error::from(std::io::ErrorKind::InvalidInput))?;
        Ok(at as u64)
    }
}

impl Disk for Memory {
    fn set_len(&mut self, len: u64) -> std::io::Result<()> {
        self.shared.borrow_mut().data.resize(len as usize, 0);
        Ok(())
    }
}

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let ops: Vec<(String, String, String)> = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let disk = Memory::default();
            let mut store = Store::open(disk.clone()).unwrap();
            ops.into_iter().map(|(op, key, value)| {
                let answer = match op.as_str() {
                    "put" => store.put(&key, value.as_bytes()).map_or("error", |_| "ok").to_string(),
                    "delete" => store.delete(&key).map_or("error".into(), |b| b.to_string()),
                    "fail" => { disk.shared.borrow_mut().budget = Some(key.parse().unwrap()); "ok".into() }
                    "get" => {
                        disk.shared.borrow_mut().read = 0;
                        let found = store.get(&key);
                        let read = disk.shared.borrow().read;
                        match found {
                            Ok(Some(v)) if read < v.len() => "value was kept in memory".into(),
                            Ok(Some(v)) if read > v.len() + key.len() + 4096 => format!("get read {read} bytes"),
                            Ok(Some(v)) => format!("value {}", String::from_utf8_lossy(&v)),
                            Ok(None) => "none".into(),
                            Err(e) => format!("get failed: {e}"),
                        }
                    }
                    _ => {
                        if op == "crash" {
                            let mut s = disk.shared.borrow_mut();
                            let keep = s.data.len().saturating_sub(key.parse().unwrap());
                            s.data.truncate(keep);
                        }
                        store = Store::open(Memory { shared: disk.shared.clone(), pos: 0 }).unwrap();
                        "opened".into()
                    }
                };
                format!("{answer} {}", disk.shared.borrow().data.len())
            }).collect::<Vec<_>>()
        })
    }));
}
```

### Editorial
Every change follows the same order: write the record, then move `end`, then update the index. A failure at any point before the index changes leaves the old state visible.

`append` repairs the disk after a failure. Without `set_len`, a shorter record written over the partial one would leave a few old bytes behind it. The next `open` would stop there and discard every later record. The store would appear to work until the first restart.

`open` truncates for the same reason. If the torn bytes stayed, they would sit between the old records and the new ones.

If `set_len` fails as well, this version returns that error while garbage remains after `end`. A stricter store marks itself as failed and refuses further writes until it is opened again.

A successful `write_all` on a file means that the operating system has the data. It can still be lost if the machine loses power. `File::sync_data` waits for the device. The program at the end of this chapter calls it after every write.

```rust
use std::collections::HashMap;
use std::io::{self, Read, Seek, SeekFrom, Write};

trait Disk: Read + Write + Seek {
    fn set_len(&mut self, len: u64) -> io::Result<()>;
}

const TOMBSTONE: u32 = u32::MAX;

fn crc32(bytes: &[u8]) -> u32 {
    let mut crc = !0u32;
    for &b in bytes {
        crc ^= u32::from(b);
        for _ in 0..8 {
            crc = (crc >> 1) ^ (0xEDB8_8320 & (crc & 1).wrapping_neg());
        }
    }
    !crc
}

fn encode(key: &str, value: Option<&[u8]>) -> io::Result<Vec<u8>> {
    let too_long = |_| io::Error::new(io::ErrorKind::InvalidInput, "record is too long");
    let key_len = u16::try_from(key.len()).map_err(too_long)?;
    let value_len = value.map_or(Ok(TOMBSTONE), |v| u32::try_from(v.len())).map_err(too_long)?;
    let mut out = vec![0; 4];
    out.extend_from_slice(&key_len.to_le_bytes());
    out.extend_from_slice(&value_len.to_le_bytes());
    out.extend_from_slice(key.as_bytes());
    out.extend_from_slice(value.unwrap_or_default());
    let crc = crc32(&out[4..]);
    out[..4].copy_from_slice(&crc.to_le_bytes());
    Ok(out)
}

/// The key, the value length (None for a tombstone) and the record size.
fn decode(log: &[u8]) -> Option<(&str, Option<usize>, usize)> {
    let crc = u32::from_le_bytes(log.get(..4)?.try_into().ok()?);
    let key_len = u16::from_le_bytes(log.get(4..6)?.try_into().ok()?) as usize;
    let value_len = u32::from_le_bytes(log.get(6..10)?.try_into().ok()?);
    let value_len = (value_len != TOMBSTONE).then(|| value_len as usize);
    let size = 10 + key_len + value_len.unwrap_or(0);
    if crc32(log.get(4..size)?) != crc {
        return None;
    }
    Some((std::str::from_utf8(&log[10..10 + key_len]).ok()?, value_len, size))
}

struct Store<D> {
    disk: D,
    end: u64,
    index: HashMap<String, (u64, usize)>,
}

impl<D: Disk> Store<D> {
    fn open(mut disk: D) -> io::Result<Self> {
        let mut log = Vec::new();
        disk.seek(SeekFrom::Start(0))?;
        disk.read_to_end(&mut log)?;
        let mut index = HashMap::new();
        let mut at = 0;
        while let Some((key, value_len, size)) = decode(&log[at..]) {
            match value_len {
                Some(len) => { index.insert(key.to_owned(), ((at + 10 + key.len()) as u64, len)); }
                None => { index.remove(key); }
            }
            at += size;
        }
        if at < log.len() {
            disk.set_len(at as u64)?;
        }
        Ok(Self { disk, end: at as u64, index })
    }

    fn append(&mut self, record: &[u8]) -> io::Result<()> {
        self.disk.seek(SeekFrom::Start(self.end))?;
        if let Err(e) = self.disk.write_all(record).and_then(|_| self.disk.flush()) {
            self.disk.set_len(self.end)?;
            return Err(e);
        }
        self.end += record.len() as u64;
        Ok(())
    }

    fn put(&mut self, key: &str, value: &[u8]) -> io::Result<()> {
        let at = self.end + 10 + key.len() as u64;
        self.append(&encode(key, Some(value))?)?;
        self.index.insert(key.to_owned(), (at, value.len()));
        Ok(())
    }

    fn get(&mut self, key: &str) -> io::Result<Option<Vec<u8>>> {
        let (at, len) = match self.index.get(key) {
            Some(&found) => found,
            None => return Ok(None),
        };
        let mut value = vec![0; len];
        self.disk.seek(SeekFrom::Start(at))?;
        self.disk.read_exact(&mut value)?;
        Ok(Some(value))
    }

    fn delete(&mut self, key: &str) -> io::Result<bool> {
        if !self.index.contains_key(key) {
            return Ok(false);
        }
        self.append(&encode(key, None)?)?;
        self.index.remove(key);
        Ok(true)
    }
}
```

## Merge sorted streams with a heap
id: merge_streams
minutes: 11
summary: Keep the next item of every stream in a heap and refill from the stream that supplied the smallest one.
concepts: BinaryHeap, Reverse, iterators, k-way merge

Compaction reads several sorted files and writes one. Loading everything and sorting it again would need memory for all of the data. A merge holds one item per input.

```rust
use std::cmp::Reverse;
use std::collections::BinaryHeap;

fn merge<I: Iterator<Item = u32>>(mut streams: Vec<I>) -> impl Iterator<Item = (u32, usize)> {
    let mut heap: BinaryHeap<_> = streams.iter_mut().enumerate()
        .filter_map(|(i, s)| s.next().map(|x| Reverse((x, i))))
        .collect();
    std::iter::from_fn(move || {
        let Reverse((x, i)) = heap.pop()?;
        if let Some(next) = streams[i].next() {
            heap.push(Reverse((next, i)));
        }
        Some((x, i))
    })
}

fn main() {
    let streams = vec![vec![1, 4, 9], vec![], vec![2, 4]];
    let merged: Vec<_> = merge(streams.into_iter().map(Vec::into_iter).collect()).collect();
    assert_eq!(merged, [(1, 0), (2, 2), (4, 0), (4, 2), (9, 0)]);

    let endless = merge(vec![(0..).step_by(3), (1..).step_by(3)]);
    assert_eq!(endless.take(4).map(|(x, _)| x).collect::<Vec<_>>(), [0, 1, 3, 4]);
}
```

| Popped | Refilled from | Heap afterward |
|---|---|---|
| (1, 0) | stream 0 gives 4 | (2, 2), (4, 0) |
| (2, 2) | stream 2 gives 4 | (4, 0), (4, 2) |
| (4, 0) | stream 0 gives 9 | (4, 2), (9, 0) |

The heap holds at most one item per stream, so n items from k streams take O(n log k) time. Comparing the first item of every stream instead would take O(nk).

The stream index breaks ties. Equal values come out in the order of their streams, which lets the caller decide which copy wins.

`from_fn` turns the closure into an iterator. `move` gives it ownership of the heap and the streams. The second assertion works on endless inputs because nothing is read before it is needed.

## Compact segments without loading them
id: compact_segments
summary: Merge sorted segments lazily, keep the newest version of each key and drop tombstones only when it is safe.
difficulty: hard
minutes: 45
concepts: k-way merge, BinaryHeap, Iterator, LSM trees, tombstones

Storage engines such as RocksDB write immutable sorted files called segments and merge them in the background. Implement `compact(segments, full)`, which returns an iterator over the merged entries.

Segments are ordered from oldest to newest. Each yields `(key, value)` pairs with strictly ascending keys, and a value of `None` is a tombstone. The output has strictly ascending keys and contains the newest entry for each key.

If `full` is true, the segments include the oldest data and tombstones can be dropped. If it is false, older segments exist outside this merge. Keep the tombstones, because dropping one would bring a deleted value back.

Work lazily. Hold at most one entry per segment, plus the one being returned. The grader counts how many entries you read before the first output. It also merges 20,000 segments, so comparing all of them for each output is too slow.

### Hints
- Order the heap by key and then by newest segment first. Reverse on the right parts of a tuple gives you that.
- After popping the winner, pop and discard every entry with the same key. Refill from each segment you pop.
- A dropped tombstone must not end the iteration. Continue with the next key.

### Starter
```rust
type Entry = (String, Option<String>);

struct Compact<I> {
    segments: Vec<I>,
}

fn compact<I: Iterator<Item = Entry>>(segments: Vec<I>, full: bool) -> Compact<I> {
    Compact { segments }
}

impl<I: Iterator<Item = Entry>> Iterator for Compact<I> {
    type Item = Entry;

    fn next(&mut self) -> Option<Entry> {
        None
    }
}
```

### Solution
```rust
use std::cmp::Reverse;
use std::collections::BinaryHeap;

type Entry = (String, Option<String>);

struct Compact<I> {
    segments: Vec<I>,
    // The greatest element has the smallest key, then the newest segment.
    heap: BinaryHeap<(Reverse<String>, usize, Option<String>)>,
    full: bool,
}

fn compact<I: Iterator<Item = Entry>>(segments: Vec<I>, full: bool) -> Compact<I> {
    let mut merge = Compact { heap: BinaryHeap::with_capacity(segments.len()), segments, full };
    for i in 0..merge.segments.len() {
        merge.refill(i);
    }
    merge
}

impl<I: Iterator<Item = Entry>> Compact<I> {
    fn refill(&mut self, i: usize) {
        if let Some((key, value)) = self.segments[i].next() {
            self.heap.push((Reverse(key), i, value));
        }
    }
}

impl<I: Iterator<Item = Entry>> Iterator for Compact<I> {
    type Item = Entry;

    fn next(&mut self) -> Option<Entry> {
        loop {
            let (Reverse(key), i, value) = self.heap.pop()?;
            self.refill(i);
            while self.heap.peek().map_or(false, |(k, _, _)| k.0 == key) {
                let (_, older, _) = self.heap.pop()?;
                self.refill(older);
            }
            if value.is_some() || !self.full {
                return Some((key, value));
            }
        }
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(segments, full, many):
    if many:
        return [str(many * 10), "sorted", "lazy"]
    newest = {}
    for segment in segments:
        newest.update({k: v for k, v in segment})
    out = [f"{k}={newest[k]}" if newest[k] is not None else f"{k} deleted"
           for k in sorted(newest, key=str.encode) if newest[k] is not None or not full]
    return out + ["lazy"]


def cases():
    a = [["a", "1"], ["b", "1"], ["d", "1"]]
    b = [["b", None], ["c", "2"], ["d", "2"]]
    c = [["a", None], ["d", None], ["e", "3"]]
    wide = [[[f"k{j:03}", None if (i + j) % 7 == 0 else f"{i}.{j}"] for j in range(i, 120, i % 5 + 1)] for i in range(9)]
    rows = [([], True), ([[], []], False), ([a], True), ([b], True), ([b], False), ([a, b], True), ([a, b], False), ([b, a], True),
            ([a, b, c], True), ([a, b, c], False), ([[["x", None]], [["x", None]]], True), ([[["x", None]], [["x", "1"]]], True),
            ([[["x", ""], ["é", "1"], ["東", "2"]], [], [["", "0"], ["z", "3"]]], True), (wide, True), (wide, False)]
    return ([{"segments": s, "full": f, "many": 0} for s, f in rows]
            + [{"segments": [], "full": True, "many": 20_000, "_name": "20,000 segments"}])


def build():
    return Problem(slug="compact_segments", title="Compact segments without loading them", difficulty="hard",
                   summary="k-way merge, BinaryHeap, Iterator, LSM trees, tombstones", params=['segments', 'full', 'many'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

/// Run `work` on its own thread and fail the case if it takes longer than `seconds`.
/// After one case ran out of time the others get 2 seconds, so the learner sees every result.
fn guarded<T: Send + 'static>(seconds: u64, late: &str, work: impl FnOnce() -> T + Send + 'static) -> T {
    static LATE: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
    let seconds = if LATE.load(std::sync::atomic::Ordering::SeqCst) { 2 } else { seconds };
    let (tx, rx) = std::sync::mpsc::channel();
    std::thread::spawn(move || {
        let _ = tx.send(std::panic::catch_unwind(std::panic::AssertUnwindSafe(work)));
    });
    match rx.recv_timeout(std::time::Duration::from_secs(seconds)) {
        Ok(Ok(value)) => value,
        Ok(Err(cause)) => match (cause.downcast_ref::<String>(), cause.downcast_ref::<&str>()) {
            (Some(text), _) => panic!("{text}"),
            (_, Some(text)) => panic!("{text}"),
            _ => panic!("the solution panicked"),
        },
        Err(_) => {
            LATE.store(true, std::sync::atomic::Ordering::SeqCst);
            panic!("{late}")
        }
    }
}
struct Counted { items: Box<dyn Iterator<Item = (String, Option<String>)>>, pulled: std::rc::Rc<std::cell::Cell<usize>> }

impl Iterator for Counted {
    type Item = (String, Option<String>);
    fn next(&mut self) -> Option<Self::Item> {
        let item = self.items.next();
        if item.is_some() { self.pulled.set(self.pulled.get() + 1); }
        item
    }
}

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let segments: Vec<Vec<(String, Option<String>)>> = gym_io::arg(args, 0);
        let full: bool = gym_io::arg(args, 1);
        let many: usize = gym_io::arg(args, 2);
        gym_io::timed(move || guarded(10, "too slow: do not compare every segment for each output", move || {
            let pulled = std::rc::Rc::new(std::cell::Cell::new(0));
            if many > 0 {
                let streams: Vec<_> = (0..many).map(|i| Counted {
                    items: Box::new((0..10).map(move |j| (format!("{:08}", j * many + i), Some(String::new())))),
                    pulled: pulled.clone(),
                }).collect();
                let (mut count, mut sorted, mut last) = (0, true, String::new());
                let mut early = 0;
                for (key, _) in compact(streams, full) {
                    if count == 0 { early = pulled.get(); }
                    sorted &= last < key;
                    last = key;
                    count += 1;
                }
                let lazy = early <= many + 1;
                return vec![count.to_string(), if sorted { "sorted" } else { "not sorted" }.into(),
                            if lazy { "lazy".into() } else { format!("read {early} entries before the first output") }];
            }
            // Before each output, a lazy merge has read the finished entries and one more per segment.
            let sizes: Vec<Vec<String>> = segments.iter().map(|s| s.iter().map(|(k, _)| k.clone()).collect()).collect();
            let streams: Vec<_> = segments.into_iter().map(|s| Counted { items: Box::new(s.into_iter()), pulled: pulled.clone() }).collect();
            let (mut out, mut lazy) = (Vec::new(), true);
            for (key, value) in compact(streams, full) {
                let passed: usize = sizes.iter().map(|keys| (keys.partition_point(|k| *k <= key) + 1).min(keys.len())).sum();
                lazy &= pulled.get() <= passed;
                out.push(value.map_or(format!("{key} deleted"), |v| format!("{key}={v}")));
            }
            out.push(if lazy { "lazy" } else { "read ahead of the output" }.into());
            out
        }))
    }));
}
```

### Editorial
The heap contains the next unread entry of each segment. For equal keys the newest segment comes out first because a larger index compares greater. The inner loop then removes the outdated versions of that key.

The tuple also compares `value` in principle. It never gets that far, since a segment has at most one entry in the heap and the pair of key and index is therefore unique.

Dropping a tombstone uses `loop` instead of recursion. A long run of deleted keys would otherwise deepen the call stack.

Consider what goes wrong if tombstones are dropped in a partial merge. The segment outside the merge still holds the old value, and with the tombstone gone a lookup finds it again. Deleted data comes back to life. Storage engines keep tombstones until they reach the oldest level for this reason.

```rust
use std::cmp::Reverse;
use std::collections::BinaryHeap;

type Entry = (String, Option<String>);

struct Compact<I> {
    segments: Vec<I>,
    // The greatest element has the smallest key, then the newest segment.
    heap: BinaryHeap<(Reverse<String>, usize, Option<String>)>,
    full: bool,
}

fn compact<I: Iterator<Item = Entry>>(segments: Vec<I>, full: bool) -> Compact<I> {
    let mut merge = Compact { heap: BinaryHeap::with_capacity(segments.len()), segments, full };
    for i in 0..merge.segments.len() {
        merge.refill(i);
    }
    merge
}

impl<I: Iterator<Item = Entry>> Compact<I> {
    fn refill(&mut self, i: usize) {
        if let Some((key, value)) = self.segments[i].next() {
            self.heap.push((Reverse(key), i, value));
        }
    }
}

impl<I: Iterator<Item = Entry>> Iterator for Compact<I> {
    type Item = Entry;

    fn next(&mut self) -> Option<Entry> {
        loop {
            let (Reverse(key), i, value) = self.heap.pop()?;
            self.refill(i);
            while self.heap.peek().map_or(false, |(k, _, _)| k.0 == key) {
                let (_, older, _) = self.heap.pop()?;
                self.refill(older);
            }
            if value.is_some() || !self.full {
                return Some((key, value));
            }
        }
    }
}
```

## Run the store on a real file
id: kv_cli
minutes: 15
summary: Connect the store to a file with a small command-line program and test recovery by damaging that file.
concepts: File, OpenOptions, sync_data, CLI, recovery

Put this program in `src/main.rs`. Everything above `impl Disk for File` is the solution of the store exercise. Substitute your own.

```rust
use std::collections::HashMap;
use std::io::{self, Read, Seek, SeekFrom, Write};

trait Disk: Read + Write + Seek {
    fn set_len(&mut self, len: u64) -> io::Result<()>;
}

const TOMBSTONE: u32 = u32::MAX;

fn crc32(bytes: &[u8]) -> u32 {
    let mut crc = !0u32;
    for &b in bytes {
        crc ^= u32::from(b);
        for _ in 0..8 {
            crc = (crc >> 1) ^ (0xEDB8_8320 & (crc & 1).wrapping_neg());
        }
    }
    !crc
}

fn encode(key: &str, value: Option<&[u8]>) -> io::Result<Vec<u8>> {
    let too_long = |_| io::Error::new(io::ErrorKind::InvalidInput, "record is too long");
    let key_len = u16::try_from(key.len()).map_err(too_long)?;
    let value_len = value.map_or(Ok(TOMBSTONE), |v| u32::try_from(v.len())).map_err(too_long)?;
    let mut out = vec![0; 4];
    out.extend_from_slice(&key_len.to_le_bytes());
    out.extend_from_slice(&value_len.to_le_bytes());
    out.extend_from_slice(key.as_bytes());
    out.extend_from_slice(value.unwrap_or_default());
    let crc = crc32(&out[4..]);
    out[..4].copy_from_slice(&crc.to_le_bytes());
    Ok(out)
}

/// The key, the value length (None for a tombstone) and the record size.
fn decode(log: &[u8]) -> Option<(&str, Option<usize>, usize)> {
    let crc = u32::from_le_bytes(log.get(..4)?.try_into().ok()?);
    let key_len = u16::from_le_bytes(log.get(4..6)?.try_into().ok()?) as usize;
    let value_len = u32::from_le_bytes(log.get(6..10)?.try_into().ok()?);
    let value_len = (value_len != TOMBSTONE).then(|| value_len as usize);
    let size = 10 + key_len + value_len.unwrap_or(0);
    if crc32(log.get(4..size)?) != crc {
        return None;
    }
    Some((std::str::from_utf8(&log[10..10 + key_len]).ok()?, value_len, size))
}

struct Store<D> {
    disk: D,
    end: u64,
    index: HashMap<String, (u64, usize)>,
}

impl<D: Disk> Store<D> {
    fn open(mut disk: D) -> io::Result<Self> {
        let mut log = Vec::new();
        disk.seek(SeekFrom::Start(0))?;
        disk.read_to_end(&mut log)?;
        let mut index = HashMap::new();
        let mut at = 0;
        while let Some((key, value_len, size)) = decode(&log[at..]) {
            match value_len {
                Some(len) => { index.insert(key.to_owned(), ((at + 10 + key.len()) as u64, len)); }
                None => { index.remove(key); }
            }
            at += size;
        }
        if at < log.len() {
            disk.set_len(at as u64)?;
        }
        Ok(Self { disk, end: at as u64, index })
    }

    fn append(&mut self, record: &[u8]) -> io::Result<()> {
        self.disk.seek(SeekFrom::Start(self.end))?;
        if let Err(e) = self.disk.write_all(record).and_then(|_| self.disk.flush()) {
            self.disk.set_len(self.end)?;
            return Err(e);
        }
        self.end += record.len() as u64;
        Ok(())
    }

    fn put(&mut self, key: &str, value: &[u8]) -> io::Result<()> {
        let at = self.end + 10 + key.len() as u64;
        self.append(&encode(key, Some(value))?)?;
        self.index.insert(key.to_owned(), (at, value.len()));
        Ok(())
    }

    fn get(&mut self, key: &str) -> io::Result<Option<Vec<u8>>> {
        let (at, len) = match self.index.get(key) {
            Some(&found) => found,
            None => return Ok(None),
        };
        let mut value = vec![0; len];
        self.disk.seek(SeekFrom::Start(at))?;
        self.disk.read_exact(&mut value)?;
        Ok(Some(value))
    }

    fn delete(&mut self, key: &str) -> io::Result<bool> {
        if !self.index.contains_key(key) {
            return Ok(false);
        }
        self.append(&encode(key, None)?)?;
        self.index.remove(key);
        Ok(true)
    }
}

use std::fs::{File, OpenOptions};

impl Disk for File {
    fn set_len(&mut self, len: u64) -> io::Result<()> {
        File::set_len(self, len)
    }
}

fn main() -> io::Result<()> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let args: Vec<&str> = args.iter().map(String::as_str).collect();
    let (path, command) = match args.split_first() {
        Some((path, command)) => (path, command),
        None => {
            println!("usage: kv FILE put KEY VALUE | get KEY | delete KEY");
            return Ok(());
        }
    };
    let file = OpenOptions::new().read(true).write(true).create(true).open(path)?;
    let mut store = Store::open(file)?;
    match command {
        ["put", key, value] => store.put(key, value.as_bytes())?,
        ["get", key] => match store.get(key)? {
            Some(value) => println!("{}", String::from_utf8_lossy(&value)),
            None => println!("not found"),
        },
        ["delete", key] => println!("{}", store.delete(key)?),
        _ => return Err(io::Error::new(io::ErrorKind::InvalidInput, "unknown command")),
    }
    store.disk.sync_data()
}
```

Store two values, cut three bytes off the end of the file to imitate a crash, and read them back.

```sh
cargo run --quiet -- shop.log put tea green
cargo run --quiet -- shop.log put milk oat
truncate -s -3 shop.log
cargo run --quiet -- shop.log get tea
cargo run --quiet -- shop.log get milk
```

The last two commands print `green` and `not found`. The second record lost its value, so `open` removed what was left of it. On macOS, `truncate` is missing by default. Use `head -c 32 shop.log > cut.log` and open `cut.log`.

Inside the `impl`, `File::set_len(self, len)` calls the inherent method, which takes `&self`. Writing `self.set_len(len)` would recurse forever. `self` is already a `&mut File`, which matches the receiver of the trait method exactly, so Rust picks that one first.

`sync_data` asks the device to store the bytes and is by far the slowest step. Databases let several waiting writers share one call, which is known as group commit.

To extend the program, add a `compact` command. Write the live entries to a new file, call `sync_all` on it and then `std::fs::rename` it over the old one. A rename within one file system replaces the old file in one step, so a crash leaves either the complete old log or the complete new one.
