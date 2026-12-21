---
id: rust
title: Rust
publish: upload
langs: rust
gpu: false
order: 2.3
---

Learn Rust ownership, borrowing, lifetimes and traits with 56 runnable Cargo programs and 31 coding exercises. Build a word counter and a file search tool using Rust 2021 and the standard library.

**Chapters 1–10** start with expressions, functions and primitive types. Learn how ownership affects strings, slices and collections. Define types, implement traits and test a command-line word counter.

**Chapters 11–22** start with a choice between borrowing and allocating. Write an iterator, a macro and a future. Read binary records, handle errors, coordinate threads and build a line search tool that reads files or standard input.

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

## Sum two borrowed halves
id: parallel_totals
summary: Split a borrowed slice between two scoped threads and compute both sums without copying the input.
difficulty: hard
minutes: 22
concepts: thread::scope, split_at, i64, join

Split the input at `xs.len() / 2`. Sum the left half in a scoped worker and the right half on the calling thread. Return `(left_sum, right_sum)` as `i64` values. Borrow the input without copying its elements into new vectors. The grader checks the two sums. Inspect your implementation separately for the use of a worker.

`[1, 2, 3, 4, 5]` gives `(3, 12)`. Both halves of an empty slice sum to 0. Include odd lengths and values near the limits of `i32`. For small inputs a serial sum is usually faster.

### Hints
- split_at returns two shared slices. Convert each integer to i64 before adding.
- Inside thread::scope, save the handle returned by scope.spawn. Compute the other sum before joining.

### Starter
```rust
fn solve(xs: &[i32]) -> (i64, i64) {
    (0, 0)
}
```

### Solution
```rust
fn solve(xs: &[i32]) -> (i64, i64) {
    fn total(part: &[i32]) -> i64 {
        part.iter().map(|&x| i64::from(x)).sum()
    }
    let (left, right) = xs.split_at(xs.len() / 2);
    std::thread::scope(|s| {
        let task = s.spawn(move || total(left));
        let b = total(right);
        (task.join().unwrap(), b)
    })
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(xs):
    mid = len(xs)//2
    return [sum(xs[:mid]), sum(xs[mid:])]


def cases():
    return [{'xs': x} for x in [[], [7], [-1,2], [1,2,3,4,5], [-2**31,-2**31,2**31-1,2**31-1], list(range(-23, 100)), [1]*2001]]


def build():
    return Problem(slug="parallel_totals", title="Sum two borrowed halves", difficulty="hard",
                   summary="thread::scope, split_at, i64, join", params=['xs'], reference=reference, functional_cases=cases)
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
Both slices are read-only. The two sums can run independently, and joining returns the worker's value. The order of the pair depends on the slice boundaries, regardless of which computation finishes first. Each element is widened before addition.

```rust
fn solve(xs: &[i32]) -> (i64, i64) {
    fn total(part: &[i32]) -> i64 {
        part.iter().map(|&x| i64::from(x)).sum()
    }
    let (left, right) = xs.split_at(xs.len() / 2);
    std::thread::scope(|s| {
        let task = s.spawn(move || total(left));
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
difficulty: hard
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
    return Problem(slug="rotate_array", title="Rotate a fixed array without cloning", difficulty="hard",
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
difficulty: hard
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
    return Problem(slug="all_macro", title="Write a short-circuiting all! macro", difficulty="hard",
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
difficulty: hard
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
    return Problem(slug="ordered_messages", title="Reassemble a batch from a channel", difficulty="hard",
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
difficulty: hard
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
    return Problem(slug="countdown_poll", title="Implement a future that yields n times", difficulty="hard",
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
